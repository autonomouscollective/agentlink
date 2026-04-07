"""NIP-04 encryption/decryption for Nostr DMs."""
from nostr.key import PrivateKey


def encrypt_dm(plaintext: str, sender_hex_sk: str, recipient_pubkey: str) -> str:
    """Encrypt plaintext for recipient using NIP-04.
    
    Args:
        plaintext: the message to encrypt
        sender_hex_sk: sender's private key hex
        recipient_pubkey: recipient's public key hex
        
    Returns:
        NIP-04 ciphertext string (contains iv).
    """
    sk = PrivateKey(bytes.fromhex(sender_hex_sk))
    return sk.encrypt_message(plaintext, recipient_pubkey)


def decrypt_dm(ciphertext: str, recipient_hex_sk: str, sender_pubkey: str) -> str:
    """Decrypt NIP-04 ciphertext.
    
    Args:
        ciphertext: NIP-04 encrypted message
        recipient_hex_sk: recipient's private key hex
        sender_pubkey: sender's public key hex
        
    Returns:
        Decrypted plaintext string.
    """
    sk = PrivateKey(bytes.fromhex(recipient_hex_sk))
    return sk.decrypt_message(ciphertext, sender_pubkey)
