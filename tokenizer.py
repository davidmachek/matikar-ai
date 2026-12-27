"""Vlastní slovník (BPE). Každá číslice je samostatný token, aby šlo počítat po číslicích."""
import sys
from tokenizers import Tokenizer, Regex, models, pre_tokenizers, decoders, trainers
import ulohy as u

SPECIAL = ["<|konec|>", "<|user|>", "<|ai|>", "<|end|>"]
# stejný vzor jako "qwen2" v llama.cpp / Ollamě
QWEN2 = r"(?i:'s|'t|'re|'ve|'m|'ll|'d)|[^\r\n\p{L}\p{N}]?\p{L}+|\p{N}| ?[^\s\p{L}\p{N}]+[\r\n]*|\s*[\r\n]+|\s+(?!\S)|\s+"


def train(path="tokenizer.json", vocab=1024, n=60000):
    u.R.seed(0)
    t = Tokenizer(models.BPE())
    t.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Split(Regex(QWEN2), "isolated"), pre_tokenizers.ByteLevel(add_prefix_space=False, use_regex=False)])
    t.decoder = decoders.ByteLevel()
    tr = trainers.BpeTrainer(vocab_size=vocab, special_tokens=SPECIAL, initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), show_progress=False)
    def it():
        for _ in range(n):
            _, q, th, a = u.sample()
            yield f"{q}\n<think>\n{th}\n</think>\n\n{a}"
    t.train_from_iterator(it(), tr)
    t.save(path)
    return t


if __name__ == "__main__":
    t = train(*sys.argv[1:])
    L = sorted(len(t.encode("".join(u.fmt(*u.sample()[1:]))).ids) for _ in range(20000))
    print("slovník", t.get_vocab_size(), "tokenů na úlohu: průměr", sum(L) / len(L), "p50", L[10000], "p99", L[-200], "max", L[-1])
