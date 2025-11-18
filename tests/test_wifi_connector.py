import unittest
from unittest.mock import patch
from wifi_connector import WiFiConnector

class FakeCompleted:
    def __init__(self, returncode=0, stdout=b'', stderr=b''):
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr

def gbk(s: str) -> bytes:
    return s.encode('gbk')

def utf8(s: str) -> bytes:
    return s.encode('utf-8')

class TestWiFiConnector(unittest.TestCase):
    def setUp(self):
        self.connector = WiFiConnector()

    @patch('subprocess.run')
    def test_encoding_detection_gbk(self, run):
        output = "\nSSID : 一加十二\n状态 : 已连接\n"  # 中文输出
        run.return_value = FakeCompleted(0, gbk(output), b'')
        ok, msg = self.connector.check_connection_status()
        self.assertTrue(ok)
        self.assertIn('已连接到', msg)

    @patch('subprocess.run')
    def test_connect_success_flow(self, run):
        def side_effect(cmd, capture_output=True, text=False, timeout=None):
            if cmd[:4] == ['netsh', 'wlan', 'add', 'profile']:
                return FakeCompleted(0, gbk('配置文件添加成功'), b'')
            if cmd[:3] == ['netsh', 'wlan', 'connect']:
                return FakeCompleted(0, gbk('已成功完成连接请求'), b'')
            if cmd[:4] == ['netsh', 'wlan', 'show', 'interfaces']:
                return FakeCompleted(0, gbk('\nSSID : 一加十二\n状态 : 已连接\n'), b'')
            if cmd[:3] == ['netsh', 'wlan', 'disconnect']:
                return FakeCompleted(0, gbk('已断开'), b'')
            if cmd[:2] == ['ping', '-n']:
                return FakeCompleted(0, utf8('Reply from 8.8.8.8: bytes=32 time=30ms TTL=117'), b'')
            return FakeCompleted(0, b'', b'')

        run.side_effect = side_effect
        ok, msg = self.connector.connect_to_wifi('一加十二', '12345678')
        self.assertTrue(ok)
        self.assertIn('成功连接到', msg)

    @patch('subprocess.run')
    def test_connect_wrong_password(self, run):
        def side_effect(cmd, capture_output=True, text=False, timeout=None):
            if cmd[:4] == ['netsh', 'wlan', 'add', 'profile']:
                return FakeCompleted(0, gbk('配置文件添加成功'), b'')
            if cmd[:3] == ['netsh', 'wlan', 'connect']:
                return FakeCompleted(0, gbk('正在连接'), b'')
            if cmd[:4] == ['netsh', 'wlan', 'show', 'interfaces']:
                return FakeCompleted(0, gbk('\nSSID : 一加十二\n状态 : 正在验证\n'), b'')
            if cmd[:2] == ['ping', '-n']:
                return FakeCompleted(1, b'', b'')
            return FakeCompleted(0, b'', b'')

        run.side_effect = side_effect
        ok, msg = self.connector.connect_to_wifi('一加十二', '00000000')
        self.assertFalse(ok)
        self.assertIn('密码错误', msg)

if __name__ == '__main__':
    unittest.main()
