# CS-402 End-Semester Examination
**Subject:** Natural Language Processing & Large Language Models | **Duration:** 180 mins | **Total Marks:** 60 | **Total Questions:** 22

> **Instructions:** All questions are compulsory. Figures to the right indicate full marks. Support your answers with relevant concepts from the course material.

## Section A — Multiple Choice Questions (8 Marks)

**Q1.** In Foundations of Natural Language Processing and Tokenization, which statement accurately describes Text preprocessing?  
*[1 Marks | Easy | Bloom: Remember | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

- A. Eliminates recurrence entirely and relies on self-attention mechanisms to model dependencies across all sequence positions in parallel
- B. Transforms raw unstructured text into standardized representations suitable for downstream computational models
- C. Measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude
- D. Simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate

**Q2.** In Word Embeddings and Recurrent Sequence Modeling, which concept factorizes a global word-word co-occurrence matrix to combine local context window efficiency with global corpus statistics?  
*[1 Marks | Easy | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

- A. Byte Pair Encoding
- B. Term Frequency-Inverse Document Frequency
- C. GloVe (Global Vectors)
- D. N-gram language models

**Q3.** In Transformer Architecture and Self-Attention Mechanisms, which concept projects queries, keys, and values into multiple lower-dimensional subspaces in parallel, enabling the model to attend jointly to syntactic and semantic relationships at different positions?  
*[1 Marks | Easy | Bloom: Remember | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]*

- A. NLP
- B. BPE
- C. WordPiece
- D. Multi-Head Attention

**Q4.** In Alignment, Retrieval-Augmented Generation, and Evaluation, which concept freezes pre-trained model weights and injects trainable low-rank decomposition matrices into attention layers, drastically reducing fine-tuning memory overhead?  
*[1 Marks | Medium | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]*

- A. Low-Rank Adaptation (LoRA)
- B. TF-IDF
- C. Subword
- D. Word2Vec

**Q5.** In Foundations of Natural Language Processing and Tokenization, select the term that accurately completes the statement: "Stemming applies heuristic suffix-stripping rules to truncate words to a common root, which is faster than ________ but can produce non-dictionary stems."  
*[1 Marks | Medium | Bloom: Apply | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

- A. Teacher forcing
- B. Lemmatization
- C. Cosine similarity
- D. Gated Recurrent Units (GRUs)

**Q6.** In Word Embeddings and Recurrent Sequence Modeling, which concept simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate?  
*[1 Marks | Medium | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

- A. Recurrent Neural Networks
- B. Backpropagation Through Time
- C. Gated Recurrent Units (GRUs)
- D. Global Vectors

**Q7.** In Transformer Architecture and Self-Attention Mechanisms, which statement accurately describes Decoder-only autoregressive models?  
*[1 Marks | Medium | Bloom: Apply | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]*

- A. Selects symbol merges based on maximizing the likelihood of the training corpus rather than raw pair frequency alone
- B. Estimate the probability of a word conditioned on the preceding n minus 1 words using the Markov assumption
- C. Factorizes a global word-word co-occurrence matrix to combine local context window efficiency with global corpus statistics
- D. Predict the next token sequentially from left-to-right context and excel at open-ended text generation and in-context learning

**Q8.** In Alignment, Retrieval-Augmented Generation, and Evaluation, select the term that accurately completes the statement: "Prompt engineering techniques such as ________ prompting encourage models to produce intermediate reasoning steps before arriving at a final answer."  
*[1 Marks | Medium | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]*

- A. Chain-of-Thought
- B. Bidirectional RNNs
- C. LSTM
- D. CBOW

## Section B — True / False Statements (4 Marks)

**Q9.** State whether the following statement is True or False: "Tokenization is the process of splitting continuous text into smaller discrete units called tokens, which may be words, characters, or subword segments."  
*[1 Marks | Easy | Bloom: Remember | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

- True
- False

**Q10.** State whether the following statement is True or False: "Backpropagation Through Time measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude."  
*[1 Marks | Easy | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

- True
- False

**Q11.** State whether the following statement is True or False: "Positional Encoding injects sequence order information into token embeddings using sinusoidal functions or learned position vectors because self-attention is inherently permutation-equivariant."  
*[1 Marks | Easy | Bloom: Remember | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]*

- True
- False

**Q12.** State whether the following statement is True or False: "Bidirectional RNNs grounds LLM responses in external knowledge by retrieving relevant document chunks via dense vector search and conditioning generation on the retrieved context."  
*[1 Marks | Easy | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]*

- True
- False

## Section C — Fill in the Blanks (8 Marks)

**Q13.** Fill in the blank (Foundations of Natural Language Processing and Tokenization): __________ estimate the probability of a word conditioned on the preceding n minus 1 words using the Markov assumption.  
*[2 Marks | Medium | Bloom: Understand | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

**Q14.** Complete the statement from Word Embeddings and Recurrent Sequence Modeling: In the context "Distributed word representations map discrete lexical items into dense continuous vector spaces where semantic similarity corresponds to geometric proximity.", the central concept referenced is __________.  
*[2 Marks | Medium | Bloom: Apply | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

**Q15.** Fill in the blank (Transformer Architecture and Self-Attention Mechanisms): __________ computes attention weights by taking the dot product of Query and Key vectors, dividing by the square root of the key dimension, and applying softmax before multiplying by Value vectors.  
*[2 Marks | Medium | Bloom: Understand | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]*

**Q16.** Complete the statement from Alignment, Retrieval-Augmented Generation, and Evaluation: In the context "Reinforcement Learning from Human Feedback (RLHF) trains a reward model from pairwise preference rankings and optimizes the policy using Proximal Policy Optimization (PPO) with a KL-divergence penalty.", the central concept referenced is __________.  
*[2 Marks | Medium | Bloom: Apply | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]*

## Section D — Short Answer Questions (20 Marks)

**Q17.** Describe a practical scenario in Foundations of Natural Language Processing and Tokenization where TF-IDF (Term Frequency-Inverse Document Frequency) is applied and explain the expected outcome.  
*[5 Marks | Medium | Bloom: Apply | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

**Q18.** Analyze the role of Word2Vec in Word Embeddings and Recurrent Sequence Modeling and compare it with Cosine similarity.  
*[5 Marks | Hard | Bloom: Analyze | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

**Q19.** Evaluate one key strength and one limitation or trade-off of Multi-Head Attention discussed in Transformer Architecture and Self-Attention Mechanisms.  
*[5 Marks | Hard | Bloom: Evaluate | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]*

**Q20.** Analyze the role of Direct Preference Optimization in Alignment, Retrieval-Augmented Generation, and Evaluation and compare it with Supervised Fine-Tuning.  
*[5 Marks | Hard | Bloom: Analyze | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]*

## Section E — Long / Analytical Questions (20 Marks)

**Q21.** Evaluate the effectiveness, assumptions, and potential limitations of Byte Pair Encoding (BPE) in Foundations of Natural Language Processing and Tokenization. Justify when alternatives such as Term Frequency-Inverse Document Frequency should be preferred.  
*[10 Marks | Hard | Bloom: Evaluate | Chapter 1: Foundations of Natural Language Processing and Tokenization]*

**Q22.** Design a structured pipeline incorporating Long Short-Term Memory and Gated Recurrent Units based on Word Embeddings and Recurrent Sequence Modeling. Specify inputs, processing stages, and evaluation criteria.  
*[10 Marks | Hard | Bloom: Create | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]*

---

# Answer Key & Bloom's Taxonomy Blueprint — CS-402 End-Semester Examination

### Q1 [MCQ | 1 Marks | Easy | Bloom: Remember | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** B. Transforms raw unstructured text into standardized representations suitable for downstream computational models
- **Explanation:** From Foundations of Natural Language Processing and Tokenization: Text preprocessing transforms raw unstructured text into standardized representations suitable for downstream computational models.
- **Bloom's Rationale:** Assesses recall of foundational terminology and facts directly stated in the source material.
- **Source Grounding:** "Text preprocessing transforms raw unstructured text into standardized representations suitable for downstream computational models."
- **Marking Scheme:**
  - 1 mark for selecting B.

### Q2 [MCQ | 1 Marks | Easy | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** C. GloVe (Global Vectors)
- **Explanation:** From Word Embeddings and Recurrent Sequence Modeling: GloVe (Global Vectors) factorizes a global word-word co-occurrence matrix to combine local context window efficiency with global corpus statistics.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "GloVe (Global Vectors) factorizes a global word-word co-occurrence matrix to combine local context window efficiency with global corpus statistics."
- **Marking Scheme:**
  - 1 mark for selecting C.

### Q3 [MCQ | 1 Marks | Easy | Bloom: Remember | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]
- **Answer:** D. Multi-Head Attention
- **Explanation:** From Transformer Architecture and Self-Attention Mechanisms: Multi-Head Attention projects queries, keys, and values into multiple lower-dimensional subspaces in parallel, enabling the model to attend jointly to syntactic and semantic relationships at different positions.
- **Bloom's Rationale:** Assesses recall of foundational terminology and facts directly stated in the source material.
- **Source Grounding:** "Multi-Head Attention projects queries, keys, and values into multiple lower-dimensional subspaces in parallel, enabling the model to attend jointly to syntactic and semantic relationships at different positions."
- **Marking Scheme:**
  - 1 mark for selecting D.

### Q4 [MCQ | 1 Marks | Medium | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]
- **Answer:** A. Low-Rank Adaptation (LoRA)
- **Explanation:** From Alignment, Retrieval-Augmented Generation, and Evaluation: Low-Rank Adaptation (LoRA) freezes pre-trained model weights and injects trainable low-rank decomposition matrices into attention layers, drastically reducing fine-tuning memory overhead.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Low-Rank Adaptation (LoRA) freezes pre-trained model weights and injects trainable low-rank decomposition matrices into attention layers, drastically reducing fine-tuning memory overhead."
- **Marking Scheme:**
  - 1 mark for selecting A.

### Q5 [MCQ | 1 Marks | Medium | Bloom: Apply | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** B. Lemmatization
- **Explanation:** From Foundations of Natural Language Processing and Tokenization: Stemming applies heuristic suffix-stripping rules to truncate words to a common root, which is faster than lemmatization but can produce non-dictionary stems.
- **Bloom's Rationale:** Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.
- **Source Grounding:** "Stemming applies heuristic suffix-stripping rules to truncate words to a common root, which is faster than lemmatization but can produce non-dictionary stems."
- **Marking Scheme:**
  - 1 mark for selecting B.

### Q6 [MCQ | 1 Marks | Medium | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** C. Gated Recurrent Units (GRUs)
- **Explanation:** From Word Embeddings and Recurrent Sequence Modeling: Gated Recurrent Units (GRUs) simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Gated Recurrent Units (GRUs) simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate."
- **Marking Scheme:**
  - 1 mark for selecting C.

### Q7 [MCQ | 1 Marks | Medium | Bloom: Apply | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]
- **Answer:** D. Predict the next token sequentially from left-to-right context and excel at open-ended text generation and in-context learning
- **Explanation:** From Transformer Architecture and Self-Attention Mechanisms: Decoder-only autoregressive models predict the next token sequentially from left-to-right context and excel at open-ended text generation and in-context learning.
- **Bloom's Rationale:** Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.
- **Source Grounding:** "Decoder-only autoregressive models predict the next token sequentially from left-to-right context and excel at open-ended text generation and in-context learning."
- **Marking Scheme:**
  - 1 mark for selecting D.

### Q8 [MCQ | 1 Marks | Medium | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]
- **Answer:** A. Chain-of-Thought
- **Explanation:** From Alignment, Retrieval-Augmented Generation, and Evaluation: Prompt engineering techniques such as Chain-of-Thought prompting encourage models to produce intermediate reasoning steps before arriving at a final answer.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Prompt engineering techniques such as Chain-of-Thought prompting encourage models to produce intermediate reasoning steps before arriving at a final answer."
- **Marking Scheme:**
  - 1 mark for selecting A.

### Q9 [True/False | 1 Marks | Easy | Bloom: Remember | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** True
- **Explanation:** True. Directly supported by Foundations of Natural Language Processing and Tokenization: Tokenization is the process of splitting continuous text into smaller discrete units called tokens, which may be words, characters, or subword segments.
- **Bloom's Rationale:** Assesses recall of foundational terminology and facts directly stated in the source material.
- **Source Grounding:** "Tokenization is the process of splitting continuous text into smaller discrete units called tokens, which may be words, characters, or subword segments."
- **Marking Scheme:**
  - 1 mark for identifying 'True' with brief justification.

### Q10 [True/False | 1 Marks | Easy | Bloom: Understand | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** False
- **Explanation:** False. In Word Embeddings and Recurrent Sequence Modeling, this property describes 'Cosine similarity', not 'Backpropagation Through Time': Cosine similarity measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Cosine similarity measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude."
- **Marking Scheme:**
  - 1 mark for identifying 'False' with brief justification.

### Q11 [True/False | 1 Marks | Easy | Bloom: Remember | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]
- **Answer:** True
- **Explanation:** True. Directly supported by Transformer Architecture and Self-Attention Mechanisms: Positional Encoding injects sequence order information into token embeddings using sinusoidal functions or learned position vectors because self-attention is inherently permutation-equivariant.
- **Bloom's Rationale:** Assesses recall of foundational terminology and facts directly stated in the source material.
- **Source Grounding:** "Positional Encoding injects sequence order information into token embeddings using sinusoidal functions or learned position vectors because self-attention is inherently permutation-equivariant."
- **Marking Scheme:**
  - 1 mark for identifying 'True' with brief justification.

### Q12 [True/False | 1 Marks | Easy | Bloom: Understand | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]
- **Answer:** False
- **Explanation:** False. In Alignment, Retrieval-Augmented Generation, and Evaluation, this property describes 'Retrieval-Augmented Generation (RAG)', not 'Bidirectional RNNs': Retrieval-Augmented Generation (RAG) grounds LLM responses in external knowledge by retrieving relevant document chunks via dense vector search and conditioning generation on the retrieved context.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Retrieval-Augmented Generation (RAG) grounds LLM responses in external knowledge by retrieving relevant document chunks via dense vector search and conditioning generation on the retrieved context."
- **Marking Scheme:**
  - 1 mark for identifying 'False' with brief justification.

### Q13 [Fill in the Blank | 2 Marks | Medium | Bloom: Understand | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** N-gram language models
- **Explanation:** The missing term 'N-gram language models' comes directly from Foundations of Natural Language Processing and Tokenization: N-gram language models estimate the probability of a word conditioned on the preceding n minus 1 words using the Markov assumption.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "N-gram language models estimate the probability of a word conditioned on the preceding n minus 1 words using the Markov assumption."
- **Marking Scheme:**
  - 2 marks for exact term 'N-gram language models' (or accepted equivalent).

### Q14 [Fill in the Blank | 2 Marks | Medium | Bloom: Apply | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** Cosine similarity
- **Explanation:** The missing term 'Cosine similarity' comes directly from Word Embeddings and Recurrent Sequence Modeling: Distributed word representations map discrete lexical items into dense continuous vector spaces where semantic similarity corresponds to geometric proximity.
- **Bloom's Rationale:** Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.
- **Source Grounding:** "Distributed word representations map discrete lexical items into dense continuous vector spaces where semantic similarity corresponds to geometric proximity."
- **Marking Scheme:**
  - 2 marks for exact term 'Cosine similarity' (or accepted equivalent).

### Q15 [Fill in the Blank | 2 Marks | Medium | Bloom: Understand | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]
- **Answer:** Scaled Dot-Product Attention
- **Explanation:** The missing term 'Scaled Dot-Product Attention' comes directly from Transformer Architecture and Self-Attention Mechanisms: Scaled Dot-Product Attention computes attention weights by taking the dot product of Query and Key vectors, dividing by the square root of the key dimension, and applying softmax before multiplying by Value vectors.
- **Bloom's Rationale:** Evaluates comprehension of core mechanisms, definitions, and relationships explained in the chapter.
- **Source Grounding:** "Scaled Dot-Product Attention computes attention weights by taking the dot product of Query and Key vectors, dividing by the square root of the key dimension, and applying softmax before multiplying by Value vectors."
- **Marking Scheme:**
  - 2 marks for exact term 'Scaled Dot-Product Attention' (or accepted equivalent).

### Q16 [Fill in the Blank | 2 Marks | Medium | Bloom: Apply | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]
- **Answer:** Reinforcement Learning from Human Feedback (RLHF)
- **Explanation:** The missing term 'Reinforcement Learning from Human Feedback (RLHF)' comes directly from Alignment, Retrieval-Augmented Generation, and Evaluation: Reinforcement Learning from Human Feedback (RLHF) trains a reward model from pairwise preference rankings and optimizes the policy using Proximal Policy Optimization (PPO) with a KL-divergence penalty.
- **Bloom's Rationale:** Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.
- **Source Grounding:** "Reinforcement Learning from Human Feedback (RLHF) trains a reward model from pairwise preference rankings and optimizes the policy using Proximal Policy Optimization (PPO) with a KL-divergence penalty."
- **Marking Scheme:**
  - 2 marks for exact term 'Reinforcement Learning from Human Feedback (RLHF)' (or accepted equivalent).

### Q17 [Short Answer | 5 Marks | Medium | Bloom: Apply | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** TF-IDF (Term Frequency-Inverse Document Frequency) weights a term proportionally to its frequency in a document and inversely proportionally to the number of documents containing it across the corpus. Additionally, Tokenization is the process of splitting continuous text into smaller discrete units called tokens, which may be words, characters, or subword segments.
- **Explanation:** Expected response synthesizes core statements from Foundations of Natural Language Processing and Tokenization.
- **Bloom's Rationale:** Tests ability to apply chapter concepts and principles to concrete scenarios or problem contexts.
- **Source Grounding:** "TF-IDF (Term Frequency-Inverse Document Frequency) weights a term proportionally to its frequency in a document and inversely proportionally to the number of documents containing it across the corpus."
- **Marking Scheme:**
  - 2 mark(s): Accurate explanation of TF-IDF (Term Frequency-Inverse Document Frequency) grounded in the source text.
  - 3 mark(s): Clear connection to Subword or practical impact.

### Q18 [Short Answer | 5 Marks | Hard | Bloom: Analyze | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** Word2Vec learns dense embeddings through two shallow neural architectures: Continuous Bag-of-Words (CBOW), which predicts a target word from surrounding context, and Skip-gram, which predicts context words from a target word. Additionally, Cosine similarity measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude.
- **Explanation:** Expected response synthesizes core statements from Word Embeddings and Recurrent Sequence Modeling.
- **Bloom's Rationale:** Requires breaking down components, comparing trade-offs, or examining cause-and-effect relationships.
- **Source Grounding:** "Word2Vec learns dense embeddings through two shallow neural architectures: Continuous Bag-of-Words (CBOW), which predicts a target word from surrounding context, and Skip-gram, which predicts context words from a target word."
- **Marking Scheme:**
  - 2 mark(s): Accurate explanation of Word2Vec grounded in the source text.
  - 3 mark(s): Clear connection to Cosine similarity or practical impact.

### Q19 [Short Answer | 5 Marks | Hard | Bloom: Evaluate | Chapter 3: Transformer Architecture and Self-Attention Mechanisms]
- **Answer:** Scaling by the inverse square root of the key dimension prevents large dot products from pushing the softmax function into regions with extremely small gradients. Additionally, FlashAttention optimizes attention computation on GPUs by tiling memory reads and writes in fast on-chip SRAM to avoid materializing the full quadratic attention matrix in high-bandwidth memory.
- **Explanation:** Expected response synthesizes core statements from Transformer Architecture and Self-Attention Mechanisms.
- **Bloom's Rationale:** Assesses critical judgment regarding effectiveness, limitations, or design choices from the material.
- **Source Grounding:** "Scaling by the inverse square root of the key dimension prevents large dot products from pushing the softmax function into regions with extremely small gradients."
- **Marking Scheme:**
  - 2 mark(s): Accurate explanation of Multi-Head Attention grounded in the source text.
  - 3 mark(s): Clear connection to FlashAttention or practical impact.

### Q20 [Short Answer | 5 Marks | Hard | Bloom: Analyze | Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation]
- **Answer:** Direct Preference Optimization (DPO) bypasses explicit reward modeling by directly optimizing the language model policy on human preference pairs using a closed-form classification objective. Additionally, Supervised Fine-Tuning (SFT) adapts a base language model using curated prompt-response demonstrations written or verified by human annotators.
- **Explanation:** Expected response synthesizes core statements from Alignment, Retrieval-Augmented Generation, and Evaluation.
- **Bloom's Rationale:** Requires breaking down components, comparing trade-offs, or examining cause-and-effect relationships.
- **Source Grounding:** "Direct Preference Optimization (DPO) bypasses explicit reward modeling by directly optimizing the language model policy on human preference pairs using a closed-form classification objective."
- **Marking Scheme:**
  - 2 mark(s): Accurate explanation of Direct Preference Optimization grounded in the source text.
  - 3 mark(s): Clear connection to Supervised Fine-Tuning or practical impact.

### Q21 [Long Answer | 10 Marks | Hard | Bloom: Evaluate | Chapter 1: Foundations of Natural Language Processing and Tokenization]
- **Answer:** 1. Core Principle (Byte Pair Encoding (BPE)): Byte Pair Encoding (BPE) is a subword tokenization algorithm that iteratively merges the most frequent adjacent character or symbol pairs to build a compact vocabulary.
2. Mechanism & Comparison (Term Frequency-Inverse Document Frequency): TF-IDF (Term Frequency-Inverse Document Frequency) weights a term proportionally to its frequency in a document and inversely proportionally to the number of documents containing it across the corpus.
3. Practical Implications: Lemmatization reduces inflected word forms to their canonical dictionary base form, known as a lemma, by considering morphological analysis and part-of-speech context.
- **Explanation:** Comprehensive model answer grounded across key paragraphs of Chapter 1: Foundations of Natural Language Processing and Tokenization.
- **Bloom's Rationale:** Assesses critical judgment regarding effectiveness, limitations, or design choices from the material.
- **Source Grounding:** "Byte Pair Encoding (BPE) is a subword tokenization algorithm that iteratively merges the most frequent adjacent character or symbol pairs to build a compact vocabulary."
- **Marking Scheme:**
  - 3 mark(s): Clear conceptual foundation of Byte Pair Encoding (BPE) aligned with source material.
  - 3 mark(s): Detailed analysis/application connecting Term Frequency-Inverse Document Frequency and mechanisms.
  - 4 mark(s): Structured reasoning, trade-offs/limitations, and coherent presentation.

### Q22 [Long Answer | 10 Marks | Hard | Bloom: Create | Chapter 2: Word Embeddings and Recurrent Sequence Modeling]
- **Answer:** 1. Core Principle (Long Short-Term Memory): Long Short-Term Memory (LSTM) networks mitigate vanishing gradients through gated memory cells comprising an input gate, a forget gate, and an output gate.
2. Mechanism & Comparison (Gated Recurrent Units): Gated Recurrent Units (GRUs) simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate.
3. Practical Implications: Bidirectional RNNs concatenate hidden states from forward and backward passes so each token representation captures both left and right context.
- **Explanation:** Comprehensive model answer grounded across key paragraphs of Chapter 2: Word Embeddings and Recurrent Sequence Modeling.
- **Bloom's Rationale:** Requires synthesizing concepts from the chapter to propose or design a structured solution.
- **Source Grounding:** "Long Short-Term Memory (LSTM) networks mitigate vanishing gradients through gated memory cells comprising an input gate, a forget gate, and an output gate."
- **Marking Scheme:**
  - 3 mark(s): Clear conceptual foundation of Long Short-Term Memory aligned with source material.
  - 3 mark(s): Detailed analysis/application connecting Gated Recurrent Units and mechanisms.
  - 4 mark(s): Structured reasoning, trade-offs/limitations, and coherent presentation.
