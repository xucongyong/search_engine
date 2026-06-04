import jieba
from core.antispam import get_simhash

def test_get_simhash():
    text1 = "这是一个测试文本"
    text2 = "这是一个测试文本"
    text3 = "这是另一个不同的文本"
    
    hash1 = get_simhash(text1)
    hash2 = get_simhash(text2)
    hash3 = get_simhash(text3)
    
    assert hash1 == hash2
    assert hash1 != hash3
    assert isinstance(hash1, int)
