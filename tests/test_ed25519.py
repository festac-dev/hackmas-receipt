import unittest

from receipt_sprite import ed25519

# RFC 8032 section 7.1 test vectors 1 and 2.
V1_SEED = bytes.fromhex(
    "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60")
V1_PUB = bytes.fromhex(
    "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a")
V1_SIG = bytes.fromhex(
    "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
    "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b")
V2_SEED = bytes.fromhex(
    "4ccd089b28ff96da9db6c346ec114e0f5b8a319f35aba624da8cf6ed4fb8a6fb")
V2_PUB = bytes.fromhex(
    "3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
V2_SIG = bytes.fromhex(
    "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da"
    "085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")


class Rfc8032Vectors(unittest.TestCase):
    def test_vector_1_empty_message(self):
        self.assertEqual(ed25519.public_key(V1_SEED), V1_PUB)
        self.assertEqual(ed25519.sign(V1_SEED, b""), V1_SIG)
        self.assertTrue(ed25519.verify(V1_PUB, b"", V1_SIG))

    def test_vector_2_one_byte_message(self):
        self.assertEqual(ed25519.public_key(V2_SEED), V2_PUB)
        self.assertEqual(ed25519.sign(V2_SEED, b"\x72"), V2_SIG)
        self.assertTrue(ed25519.verify(V2_PUB, b"\x72", V2_SIG))


class Rejection(unittest.TestCase):
    def test_wrong_message_and_tampered_signature(self):
        self.assertFalse(ed25519.verify(V1_PUB, b"x", V1_SIG))
        bad = bytearray(V1_SIG); bad[40] ^= 1
        self.assertFalse(ed25519.verify(V1_PUB, b"", bytes(bad)))

    def test_s_plus_l_rejected(self):
        s = int.from_bytes(V1_SIG[32:], "little") + ed25519._L
        forged = V1_SIG[:32] + s.to_bytes(32, "little")
        self.assertFalse(ed25519.verify(V1_PUB, b"", forged))

    def test_small_order_public_key_rejected(self):
        identity = (1).to_bytes(32, "little")  # y=1, x=0: identity point
        self.assertFalse(ed25519.verify(identity, b"", V1_SIG))

    def test_malformed_inputs_never_raise(self):
        self.assertFalse(ed25519.verify(b"", b"", b""))
        self.assertFalse(ed25519.verify(V1_PUB, b"", b"\x00" * 63))
        self.assertFalse(ed25519.verify(b"\xff" * 32, b"", V1_SIG))


if __name__ == "__main__":
    unittest.main()
