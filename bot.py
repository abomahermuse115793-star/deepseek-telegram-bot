import os, logging
from urllib.parse import urlparse
import httpx
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters
load_dotenv()
logging.basicConfig(level=logging.INFO)
logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('httpcore').setLevel(logging.WARNING)
log=logging.getLogger('bot')

def configuration():
    token=os.getenv('TELEGRAM_BOT_TOKEN','').strip()
    url=os.getenv('INFERENCE_URL','').strip()
    key=os.getenv('INFERENCE_API_KEY','').strip()
    ids=os.getenv('ALLOWED_USER_IDS','').strip()
    if not all((token,url,key,ids)): raise RuntimeError('Missing required configuration')
    u=urlparse(url)
    if u.scheme!='https' and not (u.scheme=='http' and u.hostname in ('127.0.0.1','localhost')): raise RuntimeError('Inference URL requires HTTPS')
    allowed={int(x.strip()) for x in ids.split(',') if x.strip()}
    if not allowed: raise RuntimeError('ALLOWED_USER_IDS required')
    return token,url,key,allowed

async def generate_reply(client,url,key,history,text):
    messages=list(history[-6:])+[{'role':'user','content':text}]
    response=await client.post(url,headers={'Authorization':'Bearer '+key},json={'messages':messages,'max_tokens':256})
    response.raise_for_status()
    answer=response.json()['choices'][0]['message']['content'].strip()
    if not answer: raise ValueError('Empty response')
    return answer,(messages+[{'role':'assistant','content':answer}])[-6:]

async def start(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('أهلاً! /id لمعرفة رقمك و /reset لمسح المحادثة المؤقتة.')
async def identify(update:Update,context:ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text('رقم Telegram الخاص بك: '+str(update.effective_user.id))
async def reset(update:Update,context:ContextTypes.DEFAULT_TYPE):
    context.user_data.pop('history',None)
    await update.message.reply_text('تم مسح المحادثة المؤقتة.')
async def chat(update:Update,context:ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in context.application.bot_data['allowed']:
        await update.message.reply_text('المحادثة متاحة للمستخدمين المصرح لهم فقط.'); return
    text=(update.message.text or '').strip()
    if not text: return
    if len(text)>4000:
        await update.message.reply_text('رجاءً اختصر الرسالة إلى 4000 حرف.'); return
    try:
        await update.message.chat.send_action('typing')
        async with httpx.AsyncClient(timeout=180.0) as client:
            answer,history=await generate_reply(client,context.application.bot_data['url'],context.application.bot_data['key'],context.user_data.get('history',[]),text)
        context.user_data['history']=history
        for i in range(0,len(answer),4000): await update.message.reply_text(answer[i:i+4000])
    except Exception as exc:
        log.error('Inference failed: %s',type(exc).__name__)
        await update.message.reply_text('تعذر الوصول للنموذج الآن، حاول لاحقاً.')

def main():
    token,url,key,allowed=configuration()
    app=Application.builder().token(token).concurrent_updates(False).build()
    app.bot_data.update(url=url,key=key,allowed=allowed)
    private=filters.ChatType.PRIVATE
    app.add_handler(CommandHandler('start',start,filters=private))
    app.add_handler(CommandHandler('id',identify,filters=private))
    app.add_handler(CommandHandler('reset',reset,filters=private))
    app.add_handler(MessageHandler(private & filters.TEXT & ~filters.COMMAND,chat))
    app.run_polling(drop_pending_updates=False)
if __name__=='__main__': main()
