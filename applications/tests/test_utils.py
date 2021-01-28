from ..utils import generate_secret_key


def test_generate_secret_key():
    secret_key = generate_secret_key()
    assert 999 < secret_key < 10000
    secret_key2 = generate_secret_key()
    assert secret_key != secret_key2
