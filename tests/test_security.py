import unittest
from security.url_validator import is_public_ip, validate_url
class SecurityTests(unittest.TestCase):
    def test_private_ips_blocked(self):
        for ip in ("127.0.0.1","10.0.0.1","192.168.1.1","169.254.169.254","::1"):
            self.assertFalse(is_public_ip(ip),ip)
    def test_public_ip_allowed(self): self.assertTrue(is_public_ip("8.8.8.8"))
    def test_schemes_ports_credentials(self):
        self.assertTrue(validate_url("https://example.com")[0])
        self.assertFalse(validate_url("file:///etc/passwd")[0])
        self.assertFalse(validate_url("http://example.com:8080")[0])
        self.assertFalse(validate_url("https://user:pass@example.com")[0])
if __name__=="__main__":unittest.main()
