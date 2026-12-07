import pytest
from local_silero import split_plain, validate_ssml

def test_ssml():
    assert validate_ssml('<speak>Привет! <break time="500ms"/> Мир.</speak>')
    for bad in ['<speak><break time="3s"/></speak>', '<speak><unknown/></speak>', '<!DOCTYPE speak><speak>hi</speak>', '<speak>hi']:
        with pytest.raises(ValueError):
            validate_ssml(bad)

def test_split_preserves_words():
    text = ' '.join(['слово'] * 400)
    pieces = list(split_plain(text))
    assert ' '.join(pieces) == text
    assert all(len(p) <= 700 for p in pieces)
