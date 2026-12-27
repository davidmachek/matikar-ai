"""model.pt -> matikar-<verze>-<parametry>.gguf, a když je tu Ollama, rovnou `ollama create`.

    python export.py <model.pt> <verze>          např.  python export.py model.pt 2.0
    python export.py <model.pt> <verze> --jen-gguf   (v Colabu, kde Ollama není)
"""
import argparse, json, os, shutil, subprocess
import gguf
import numpy as np
from model import load


def jmeno(verze, n):
    return f"matikar-{verze}-{n/1e9:.1f}B" if n >= 1e9 else f"matikar-{verze}-{n/1e6:.1f}M"


def export(pt, verze, tok_path="tokenizer.json", out_dir="."):
    m, d = load(pt)
    c = m.c
    name = jmeno(verze, sum(x.numel() for x in m.parameters()))
    path = f"{out_dir}/{name}.gguf"
    w = gguf.GGUFWriter(path, "llama")
    w.add_name(name)
    w.add_context_length(c.ctx); w.add_embedding_length(c.dim); w.add_block_count(c.layers)
    w.add_feed_forward_length(c.ff); w.add_head_count(c.heads); w.add_head_count_kv(c.heads)
    w.add_layer_norm_rms_eps(c.eps); w.add_rope_freq_base(c.theta); w.add_rope_dimension_count(c.dim // c.heads)
    w.add_vocab_size(c.vocab); w.add_file_type(gguf.LlamaFileType.ALL_F32)

    t = json.load(open(tok_path))
    vocab = sorted(t["model"]["vocab"], key=t["model"]["vocab"].get)
    special = {x["content"] for x in t["added_tokens"]}
    assert len(vocab) == c.vocab
    w.add_tokenizer_model("gpt2"); w.add_tokenizer_pre("qwen2")
    w.add_token_list(vocab)
    w.add_token_types([gguf.TokenType.CONTROL if v in special else gguf.TokenType.NORMAL for v in vocab])
    w.add_token_merges([x if isinstance(x, str) else " ".join(x) for x in t["model"]["merges"]])
    w.add_bos_token_id(0); w.add_eos_token_id(vocab.index("<|end|>")); w.add_pad_token_id(0); w.add_add_bos_token(False)

    s = {k: v.float().cpu().numpy().astype(np.float32) for k, v in m.state_dict().items()}
    w.add_tensor("token_embd.weight", s["emb.weight"])
    w.add_tensor("output.weight", s["emb.weight"])
    w.add_tensor("output_norm.weight", s["norm.weight"])
    for i in range(c.layers):
        for a, b in dict(n1="attn_norm", n2="ffn_norm", q="attn_q", k="attn_k", v="attn_v", o="attn_output",
                         gate="ffn_gate", up="ffn_up", down="ffn_down").items():
            w.add_tensor(f"blk.{i}.{b}.weight", s[f"blocks.{i}.{a}.weight"])
    w.write_header_to_file(); w.write_kv_data_to_file(); w.write_tensors_to_file(); w.close()
    print(f"{path}  (krok {d['step']})")
    return name, path


def ollama_create(name, path):
    mf = open("Modelfile").read().splitlines()
    mf[0] = f"FROM {os.path.abspath(path)}"  # Ollama bere cestu relativně ke složce Modelfilu
    open(f"{path}.Modelfile", "w").write("\n".join(mf) + "\n")
    subprocess.run(["ollama", "create", name, "-f", f"{path}.Modelfile"], check=True)
    print("spusť:  ollama run", name)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("pt")
    p.add_argument("verze")
    p.add_argument("--jen-gguf", action="store_true")
    a = p.parse_args()
    name, path = export(a.pt, a.verze)
    if not a.jen_gguf and shutil.which("ollama"):
        ollama_create(name, path)
