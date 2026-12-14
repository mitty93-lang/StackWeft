# Provenance

QueueWeave was created by Adam Joseph Rivers, CEO and Founder, Synthicsoft Labs LLC.

- Original annotated online-banking support queries: [PolyAI BANKING77 at commit 57ec275](https://github.com/PolyAI-LDN/task-specific-datasets/tree/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data). [Dataset card](https://huggingface.co/datasets/PolyAI/banking77). [Casanueva et al., 2020](https://aclanthology.org/2020.nlp4convai-1.5/). Source CC BY 4.0; attribution and original license preserved.
- [Train](https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data/train.csv): SHA-256 `b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b`.
- [Test](https://raw.githubusercontent.com/PolyAI-LDN/task-specific-datasets/57ec275d8078af65b7731c2a98be812d844a6d6b/banking_data/test.csv): SHA-256 `d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d`.
- Scope: 16 fixed customer-service categories; normalized token deduplication, exact cross-split group exclusion, coarse sensitive-pattern screening and token-to-bucket projection without explicit vocabulary. Hashing is not anonymization; users should omit personal and account details before committing or sharing inputs. Original dataset rows are not bundled, and no original phrases appear in the worked examples.
