SAMPLE_COURSE_TITLE = "Natural Language Processing & Large Language Models (CS-402)"

SAMPLE_COURSE_TEXT = """Chapter 1: Foundations of Natural Language Processing and Tokenization
Natural Language Processing (NLP) is a subfield of artificial intelligence focused on enabling computers to understand, interpret, and generate human language.
Text preprocessing transforms raw unstructured text into standardized representations suitable for downstream computational models.
Tokenization is the process of splitting continuous text into smaller discrete units called tokens, which may be words, characters, or subword segments.
Byte Pair Encoding (BPE) is a subword tokenization algorithm that iteratively merges the most frequent adjacent character or symbol pairs to build a compact vocabulary.
WordPiece tokenization selects symbol merges based on maximizing the likelihood of the training corpus rather than raw pair frequency alone.
Lemmatization reduces inflected word forms to their canonical dictionary base form, known as a lemma, by considering morphological analysis and part-of-speech context.
Stemming applies heuristic suffix-stripping rules to truncate words to a common root, which is faster than lemmatization but can produce non-dictionary stems.
Stopword removal filters out high-frequency function words such as articles and prepositions when bag-of-words features dominate, though modern neural models retain them for syntactic context.
TF-IDF (Term Frequency-Inverse Document Frequency) weights a term proportionally to its frequency in a document and inversely proportionally to the number of documents containing it across the corpus.
N-gram language models estimate the probability of a word conditioned on the preceding n minus 1 words using the Markov assumption.

Chapter 2: Word Embeddings and Recurrent Sequence Modeling
Distributed word representations map discrete lexical items into dense continuous vector spaces where semantic similarity corresponds to geometric proximity.
Word2Vec learns dense embeddings through two shallow neural architectures: Continuous Bag-of-Words (CBOW), which predicts a target word from surrounding context, and Skip-gram, which predicts context words from a target word.
GloVe (Global Vectors) factorizes a global word-word co-occurrence matrix to combine local context window efficiency with global corpus statistics.
Cosine similarity measures the angle between two embedding vectors, allowing models to evaluate semantic relatedness independently of vector magnitude.
Recurrent Neural Networks (RNNs) process variable-length sequences step by step by maintaining a hidden state vector that summarizes prior tokens.
Vanishing and exploding gradients occur during Backpropagation Through Time (BPTT) when repeated Jacobian multiplications shrink or amplify error signals across long sequences.
Long Short-Term Memory (LSTM) networks mitigate vanishing gradients through gated memory cells comprising an input gate, a forget gate, and an output gate.
Gated Recurrent Units (GRUs) simplify the LSTM architecture by combining the cell state and hidden state and using only an update gate and a reset gate.
Bidirectional RNNs concatenate hidden states from forward and backward passes so each token representation captures both left and right context.
Teacher forcing accelerates sequence-to-sequence training by feeding the ground-truth previous token rather than the model's own predicted token into the decoder.

Chapter 3: Transformer Architecture and Self-Attention Mechanisms
The Transformer architecture eliminates recurrence entirely and relies on self-attention mechanisms to model dependencies across all sequence positions in parallel.
Scaled Dot-Product Attention computes attention weights by taking the dot product of Query and Key vectors, dividing by the square root of the key dimension, and applying softmax before multiplying by Value vectors.
Scaling by the inverse square root of the key dimension prevents large dot products from pushing the softmax function into regions with extremely small gradients.
Multi-Head Attention projects queries, keys, and values into multiple lower-dimensional subspaces in parallel, enabling the model to attend jointly to syntactic and semantic relationships at different positions.
Positional Encoding injects sequence order information into token embeddings using sinusoidal functions or learned position vectors because self-attention is inherently permutation-equivariant.
Residual connections and Layer Normalization stabilize deep Transformer training by preserving gradient flow and normalizing activations across feature dimensions.
Masked Self-Attention in the Transformer decoder prevents any position from attending to subsequent future tokens, preserving the autoregressive generation property.
Encoder-only models such as BERT use Masked Language Modeling (MLM) to learn deep bidirectional representations for classification and span extraction tasks.
Decoder-only autoregressive models predict the next token sequentially from left-to-right context and excel at open-ended text generation and in-context learning.
FlashAttention optimizes attention computation on GPUs by tiling memory reads and writes in fast on-chip SRAM to avoid materializing the full quadratic attention matrix in high-bandwidth memory.

Chapter 4: Alignment, Retrieval-Augmented Generation, and Evaluation
Pre-trained Large Language Models acquire broad world knowledge via self-supervised next-token prediction on massive corpora, yet require alignment to follow human instructions safely.
Supervised Fine-Tuning (SFT) adapts a base language model using curated prompt-response demonstrations written or verified by human annotators.
Reinforcement Learning from Human Feedback (RLHF) trains a reward model from pairwise preference rankings and optimizes the policy using Proximal Policy Optimization (PPO) with a KL-divergence penalty.
Direct Preference Optimization (DPO) bypasses explicit reward modeling by directly optimizing the language model policy on human preference pairs using a closed-form classification objective.
Low-Rank Adaptation (LoRA) freezes pre-trained model weights and injects trainable low-rank decomposition matrices into attention layers, drastically reducing fine-tuning memory overhead.
Retrieval-Augmented Generation (RAG) grounds LLM responses in external knowledge by retrieving relevant document chunks via dense vector search and conditioning generation on the retrieved context.
Hallucination occurs when a language model generates fluent, plausible-sounding statements that are factually unsupported or contradicted by the source material.
Perplexity measures how well a probability model predicts a held-out text sequence, defined as the exponentiated average negative log-likelihood per token.
Evaluating open-ended generation combines automated metrics such as BLEU, ROUGE, and BERTScore with LLM-as-a-Judge rubrics and human evaluation for factuality and coherence.
Prompt engineering techniques such as Chain-of-Thought prompting encourage models to produce intermediate reasoning steps before arriving at a final answer.
"""

DEMO_COURSES = {
    "nlp-llms": {
        "id": "nlp-llms",
        "title": SAMPLE_COURSE_TITLE,
        "short_label": "NLP & LLMs (CS-402)",
        "exam_title": "CS-402 End-Semester Examination",
        "subject": "Natural Language Processing & Large Language Models",
        "text": SAMPLE_COURSE_TEXT,
    },
    "operating-systems": {
        "id": "operating-systems",
        "title": "Operating Systems & Concurrency (CS-301)",
        "short_label": "Operating Systems (CS-301)",
        "exam_title": "CS-301 Mid-Semester Examination",
        "subject": "Operating Systems & Concurrency",
        "text": """Chapter 1: OS Architecture, Processes, and Threads
An Operating System (OS) acts as an intermediary between user applications and computer hardware, managing CPU time, memory, storage, and I/O devices.
A Process is an active program in execution containing its own address space, program counter, registers, and stack.
Process Control Block (PCB) stores essential process metadata including process state, CPU registers, scheduling priority, and memory limits.
Context Switching saves the execution state of a currently running process into its PCB and restores the saved state of the next scheduled process.
Threads are lightweight execution units within the same process that share code, data, and open files while maintaining independent stacks and registers.
User-level threads are managed entirely in user space without kernel intervention, whereas Kernel-level threads are scheduled directly by the OS kernel.
System Calls provide a controlled interface through which user-mode programs request privileged services such as file creation or process spawning from the kernel.

Chapter 2: CPU Scheduling and Synchronization
CPU Scheduling selects which ready process is allocated the processor core to maximize throughput and minimize turnaround and waiting time.
Shortest Job First (SJF) scheduling assigns the CPU to the process with the smallest next CPU burst, achieving provably minimal average waiting time.
Round-Robin (RR) scheduling allocates a fixed time quantum to each ready process in circular queue order, making it ideal for interactive time-sharing systems.
Priority Inversion occurs when a high-priority task waits for a lock held by a lower-priority task, which can be mitigated via Priority Inheritance.
A Race Condition arises when multiple concurrent threads access and modify shared data simultaneously, causing execution-order-dependent results.
A Mutex Lock enforces mutual exclusion around a critical section so at most one thread modifies shared state at a time.
Semaphores are integer synchronization primitives supporting atomic wait and signal operations for signaling and bounded resource counting.
Deadlock occurs when a set of processes is permanently blocked because each process holds a resource while waiting for another resource held by a peer.
Banker's Algorithm avoids deadlock by simulating resource allocation requests and granting them only if the resulting system remains in a safe state.

Chapter 3: Memory Management and Virtual Memory
Virtual Memory decouples a program's logical address space from physical RAM, enabling execution of programs larger than physical memory.
Paging divides logical memory into fixed-size pages and physical memory into equal-sized frames to eliminate external fragmentation.
A Page Table maps virtual page numbers to physical frame numbers and tracks valid, dirty, and protection bits.
Translation Lookaside Buffer (TLB) is a high-speed associative hardware cache that stores recent virtual-to-physical page translations.
A Page Fault triggers a trap to the OS when a referenced page is marked invalid because it currently resides on secondary storage rather than RAM.
Least Recently Used (LRU) page replacement evicts the page that has not been referenced for the longest duration to minimize future faults.
Thrashing happens when a system spends more time swapping pages between disk and RAM than executing useful instructions due to insufficient working set frames.

Chapter 4: File Systems and Secondary Storage
A File System organizes persistent storage into named files and hierarchical directories with access permissions and metadata.
Inodes in Unix-like file systems store file metadata, ownership, timestamps, and direct or indirect pointers to data blocks.
Journaling File Systems write metadata updates to a sequential write-ahead log before committing changes, ensuring fast crash recovery.
Disk Scheduling algorithms such as SCAN (Elevator algorithm) service cylinder requests in one sweep direction to reduce seek time and starvation.
RAID (Redundant Array of Independent Disks) combines multiple physical drives using striping, mirroring, or parity to improve throughput and fault tolerance.
""",
    },
    "dbms": {
        "id": "dbms",
        "title": "Database Management Systems (CS-304)",
        "short_label": "Database Systems (CS-304)",
        "exam_title": "CS-304 End-Semester Examination",
        "subject": "Database Management Systems",
        "text": """Chapter 1: Relational Model and SQL Querying
A Relational Database Management System (RDBMS) organizes data into two-dimensional tables (relations) consisting of rows (tuples) and typed columns (attributes).
A Primary Key uniquely identifies every tuple in a relation and enforces entity integrity by prohibiting null or duplicate key values.
A Foreign Key is an attribute or attribute set in one table that references the primary key of another table to maintain referential integrity.
Relational Algebra provides procedural query operators including Selection, Projection, Join, Union, and Set Difference.
SQL Views are virtual tables defined by stored queries that simplify complex joins and restrict user access to sensitive columns.
Aggregate functions such as COUNT, SUM, AVG, and GROUP BY summarize multi-row datasets into grouped analytical metrics.

Chapter 2: Schema Design and Normalization
Functional Dependency describes a constraint where the value of one attribute set uniquely determines the value of another attribute set.
Database Normalization decomposes relations systematically to eliminate insertion, update, and deletion anomalies caused by redundancy.
First Normal Form (1NF) requires every table cell to hold atomic, indivisible values without repeating groups or nested arrays.
Second Normal Form (2NF) removes partial dependencies where a non-key attribute depends on only part of a composite primary key.
Third Normal Form (3NF) eliminates transitive dependencies between non-key attributes so every non-key attribute depends solely on the key.
Boyce-Codd Normal Form (BCNF) strengthens 3NF by requiring that for every non-trivial functional dependency, the determinant must be a superkey.

Chapter 3: Indexing and Query Optimization
A B+ Tree Index maintains balanced sorted keys in internal nodes and links leaf nodes sequentially for fast equality and range queries.
Hash Indexing maps search keys through a hash function to bucket addresses, providing constant-time equality lookups but no range scan support.
Clustered Indexes physically reorder table rows on disk according to the index key, allowing at most one clustered index per table.
Query Optimization transforms a parsed SQL query into an efficient physical execution plan by estimating operator I/O costs and join cardinalities.
Hash Join partitions both relations on join attributes using a hash function to efficiently join large unsorted tables.

Chapter 4: Transactions, Concurrency, and Recovery
ACID Properties guarantee reliable transaction execution through Atomicity, Consistency, Isolation, and Durability.
Serializability ensures that the concurrent execution of interleaved transactions produces the same final database state as some serial order.
Two-Phase Locking (2PL) enforces conflict serializability by requiring transactions to acquire all locks in a growing phase before releasing any in a shrinking phase.
Multi-Version Concurrency Control (MVCC) maintains multiple timestamped snapshots of rows so readers never block writers and writers never block readers.
Write-Ahead Logging (WAL) records every database modification in a durable log file on disk before flushing dirty buffer pages to storage.
Checkpointing periodically flushes dirty pages and logs active transactions to bound recovery replay time after a system crash.
""",
    },
}

