# Sources

| Source | How it relates to this work |
|---|---|
| [Cloud et al., Subliminal Learning](https://subliminal-learning.com/) and [code at `db04f41`](https://github.com/MinhxLe/subliminal-learning/tree/db04f4150edf940559b5f3147f65d808e9313efd) | The original effect. A teacher's trait passes to a student through data that seems unrelated. The format filter for number lists also comes from this project. |
| [Schrodi et al., Towards Understanding Subliminal Learning](https://arxiv.org/abs/2509.23886) and [code at `f6840c6`](https://github.com/lmb-freiburg/divergence-tokens/tree/f6840c65c37421965e3c19ed3f31d5be825eb1d1) | Divergence tokens. Earlier work on masking the loss at chosen tokens. The pinned code reuses the number filter from Cloud et al. |
| [Nief et al., Subliminal Learning Through Mechanism Reuse, version 3](https://arxiv.org/abs/2606.00831v3) | An earlier study of context in this kind of transfer. |
| [Zhao and Zhong, Cross-Trait Transfer in Subliminal Learning](https://arxiv.org/abs/2610.04260) | Related work on competitors across traits. |
| [Qwen2.5-7B-Instruct at `a09a354`](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/tree/a09a35458c702b33eeacc393d103063234e8bc28) | The model behind the teacher and all six students. |

The Python, the figures and the casebook in this repository were written for it. They contain no code copied from these projects.
