import unittest
import time
from agent_net_sdk.ed25519 import generate_keypair
from crypto_signer import sign_checkpoint, verify_checkpoint_signature

class TestCryptoSigner(unittest.TestCase):
    def test_checkpoint_signing_and_verification(self):
        priv_hex, pub_hex = generate_keypair()
        session_id = "test_sess_01"
        key = "project_state"
        value = {"step": 3, "status": "active"}
        ts = time.time()

        sig_hex = sign_checkpoint(priv_hex, session_id, key, value, ts)
        self.assertEqual(len(sig_hex), 128)

        # Verification succeeds
        is_valid = verify_checkpoint_signature(pub_hex, session_id, key, value, ts, sig_hex)
        self.assertTrue(is_valid)

        # Tampered value fails verification
        tampered_val = {"step": 4, "status": "active"}
        self.assertFalse(verify_checkpoint_signature(pub_hex, session_id, key, tampered_val, ts, sig_hex))

        # Tampered key fails verification
        self.assertFalse(verify_checkpoint_signature(pub_hex, session_id, "other_key", value, ts, sig_hex))

if __name__ == "__main__":
    unittest.main()
