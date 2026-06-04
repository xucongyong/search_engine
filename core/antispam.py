import hashlib
import jieba

def get_simhash(content: str) -> int:
    """
    Generate a 64-bit SimHash fingerprint for the given content.
    """
    if not content:
        return 0
    
    # Initialize a vector of 64 zeros
    v = [0] * 64
    
    # Tokenize content
    words = jieba.lcut(content)
    
    # We can use word frequency or just 1 as weight
    # For simplicity, use 1 as weight for each token occurrence
    for word in words:
        # Generate 64-bit hash using MD5
        m = hashlib.md5()
        m.update(word.encode('utf-8'))
        full_hash = int(m.hexdigest(), 16)
        
        # Take the first 64 bits
        word_hash = full_hash & ((1 << 64) - 1)
        
        for i in range(64):
            bitmask = 1 << i
            if word_hash & bitmask:
                v[i] += 1
            else:
                v[i] -= 1
                
    # Generate the fingerprint
    fingerprint = 0
    for i in range(64):
        if v[i] > 0:
            fingerprint |= (1 << i)
            
    return fingerprint
