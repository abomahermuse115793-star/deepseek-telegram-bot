import unittest
from unittest.mock import AsyncMock,Mock
import httpx
import bot
class BotTests(unittest.IsolatedAsyncioTestCase):
    async def test_reply_and_history(self):
        req=httpx.Request('POST','https://example.test/v1/chat/completions')
        response=httpx.Response(200,request=req,json={'choices':[{'message':{'content':'Hello'}}]})
        client=Mock(); client.post=AsyncMock(return_value=response)
        text,history=await bot.generate_reply(client,'https://example.test/v1/chat/completions','secret',[],'Hi')
        self.assertEqual(text,'Hello'); self.assertEqual([m['role'] for m in history],['user','assistant'])
    async def test_server_error(self):
        req=httpx.Request('POST','https://example.test/v1/chat/completions')
        client=Mock(); client.post=AsyncMock(return_value=httpx.Response(500,request=req))
        with self.assertRaises(httpx.HTTPStatusError): await bot.generate_reply(client,'https://example.test/v1/chat/completions','secret',[],'Hi')
if __name__=='__main__': unittest.main()
