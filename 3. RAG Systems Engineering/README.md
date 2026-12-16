# Engineer a Reliable RAG Knowledge Assistant

A Google Colab-based Retrieval-Augmented Generation (RAG) engineering project that builds a traceable, access-controlled knowledge retrieval pipeline over a small enterprise-style document collection.

The project combines document parsing, metadata-aware chunking, role-based filtering, lexical and dense retrieval, Reciprocal Rank Fusion (RRF), Cross-Encoder reranking, source-attributed context assembly, grounded prompt construction, and source-level evaluation.

> **Dataset notice:** Northstar Systems and all documents in the supplied knowledge base are fictional training materials. They are not real company policies.

---

## Table of Contents

- [Project Overview](#project-overview)
- [Objectives](#objectives)
- [Architecture and Workflow](#architecture-and-workflow)
- [Technology Stack](#technology-stack)
- [Knowledge Base](#knowledge-base)
- [Retrieval Configuration](#retrieval-configuration)
- [Getting Started](#getting-started)
- [Running the Notebook](#running-the-notebook)
- [Evaluation](#evaluation)
- [Example: Broken Laptop and Reimbursement](#example-broken-laptop-and-reimbursement)
- [Optional DeepSeek Generation](#optional-deepseek-generation)
- [Security and Reliability Considerations](#security-and-reliability-considerations)
- [Limitations and Future Improvements](#limitations-and-future-improvements)
- [Repository Structure](#repository-structure)
- [Acknowledgements](#acknowledgements)

---

## Project Overview

Enterprise knowledge assistants must do more than retrieve text that looks similar to a user's question. They must retrieve information from the correct documents, respect access permissions, distinguish active policies from superseded versions, preserve source attribution, and avoid presenting unsupported claims as facts.

This project addresses those requirements through a modular RAG retrieval pipeline using the fictional **Northstar Systems** knowledge base.

The notebook is designed as a hands-on engineering lab. It implements and tests the main components individually before connecting them into a complete retrieval workflow.

### Core capabilities

- Ingest PDF, HTML, and TXT documents.
- Preserve HTML table header-to-value relationships during parsing.
- Normalize extracted text and attach trusted source metadata.
- Split documents into overlapping chunks with deterministic IDs.
- Filter chunks by role, department, access permissions, and active status **before retrieval**.
- Retrieve candidates using BM25 and dense vector search.
- Combine rankings using Reciprocal Rank Fusion.
- Rerank candidates using a Cross-Encoder.
- Assemble a bounded context with source and chunk citations.
- Construct a prompt that instructs a downstream LLM to answer from supplied evidence.
- Evaluate retrieval against labeled expected source IDs.
- Run integration checks for role scope, policy status, and pipeline structure.

---

## Objectives

The project explores several practical RAG engineering questions:

1. How can heterogeneous enterprise documents be parsed without losing useful structure?
2. How can chunks retain stable identifiers and provenance metadata?
3. How should access restrictions be enforced before retrieval?
4. What are the complementary strengths of lexical and semantic retrieval?
5. How can independent rankings be combined and reranked?
6. How can context length and source diversity be controlled?
7. How can answers be prepared for evidence-grounded generation?
8. How should retrieval quality and failure cases be evaluated?

---

## Architecture and Workflow

```mermaid
flowchart TD
    A["Knowledge Base<br/>PDF · HTML · TXT"] --> B["Parse and Normalize"]
    B --> C["Attach Manifest Metadata"]
    C --> D["Recursive Chunking<br/>420 chars · 65 overlap"]
    D --> E["Deterministic Chunk IDs"]
    E --> F["Role + Department + Active-Status Filter"]
    F --> G["Authorized Chunk Collection"]
    G --> H["BM25 Lexical Retrieval"]
    G --> I["Sentence Embeddings + FAISS"]
    H --> J["Reciprocal Rank Fusion"]
    I --> J
    J --> K["Cross-Encoder Reranking"]
    K --> L["Context Assembly<br/>Citations + Character Budget"]
    L --> M["Grounded Prompt Construction"]
    M --> N["Optional LLM Generation"]
    N --> O["Answer + Evidence Review"]
    K --> P["Source-Level Evaluation"]
    L --> P
```

### Pipeline stages

| Stage | Component | Purpose |
|---|---|---|
| 1 | Document parsing | Extract usable text from PDF, HTML, and TXT files. |
| 2 | Normalization | Standardize whitespace while retaining useful line and paragraph boundaries. |
| 3 | Metadata attachment | Associate each document with its trusted manifest fields. |
| 4 | Chunking | Create recursive, overlapping text chunks. |
| 5 | Stable identifiers | Generate deterministic chunk IDs using SHA-256. |
| 6 | Authorization filtering | Retain only active chunks permitted for the selected role and department. |
| 7 | BM25 | Retrieve keyword-relevant chunks. |
| 8 | FAISS dense retrieval | Retrieve semantically similar chunks using normalized embeddings. |
| 9 | RRF | Fuse lexical and dense rankings. |
| 10 | Cross-Encoder | Re-score and reorder the fused candidates. |
| 11 | Context assembly | Select source-attributed chunks within a character budget. |
| 12 | Grounded prompt | Prepare instructions, context, and the user question for an LLM. |
| 13 | Evaluation | Measure source-level retrieval against labeled questions. |

The required notebook workflow constructs a grounded prompt but does not require an LLM call. DeepSeek generation is provided as an optional extension.

---

## Technology Stack

| Technology / Library | Role in the project |
|---|---|
| Python | Main implementation language |
| Google Colab | Execution environment |
| `pypdf` | PDF text extraction |
| `BeautifulSoup4` | HTML parsing and table processing |
| `langchain-text-splitters` | Recursive character chunking |
| `sentence-transformers` | Text embeddings and Cross-Encoder reranking |
| `FAISS` (`faiss-cpu`) | Dense vector indexing and similarity search |
| `rank-bm25` | BM25 lexical retrieval |
| `NumPy` | Embedding array handling |
| `pandas` | Evaluation result inspection |
| `OpenAI` Python SDK | Optional OpenAI-compatible DeepSeek API call |

### Pretrained models

- **Embedding model:** `sentence-transformers/all-MiniLM-L6-v2`
- **Reranker:** `cross-encoder/ms-marco-MiniLM-L-6-v2`

The notebook downloads these models when they are first initialized. A Hugging Face token is not required for the public model downloads, although authenticated access may provide higher download rate limits.

---

## Knowledge Base

The supplied archive is `Northstar_RAG_Engineering_Dataset.zip`.

It contains seven fictional source documents, a trusted source manifest, and a labeled evaluation-question file.

### Source documents

| Source ID | File | Format | Status | Access |
|---|---|---|---|---|
| `hr_handbook` | `Employee_Handbook.pdf` | PDF | Active | employee, it_admin |
| `it_support` | `IT_Support_Guide.html` | HTML | Active | employee, it_admin |
| `finance_policy` | `Reimbursement_Policy.html` | HTML | Active | employee, it_admin |
| `remote_work` | `Remote_Work_Policy.txt` | TXT | Active | employee, it_admin |
| `finance_update` | `Policy_Updates_2026.txt` | TXT | Active | employee, it_admin |
| `finance_2025` | `Reimbursement_Policy_2025.txt` | TXT | Superseded | employee, it_admin |
| `security_admin` | `Security_Admin_Runbook.txt` | TXT | Active | it_admin only |

### Metadata and policy versioning

`source_manifest.json` supplies the source metadata used by the notebook, including:

- `source_id`
- `filename`
- `department`
- `status`
- `version`
- `effective_date`
- `access_roles`

The 2025 reimbursement policy is retained for historical comparison but is marked **superseded**. It must not be used to answer current-policy questions.

The active 2026 finance update states that:

- Expense claims must be submitted within 21 calendar days after the expense date, replacing the earlier 30-day window.
- The cap for approved replacement work laptops is INR 45,000, subject to IT assessment, manager approval before purchase, and a valid invoice.

The active reimbursement HTML document also contains a table of eligible expenses, limits, and required evidence. The parser converts table rows into labeled key-value text to preserve the relationship between each category and its corresponding conditions.

### Evaluation questions

`evaluation_questions.json` contains nine labeled questions covering:

- Single-document retrieval
- Cross-document retrieval
- Policy freshness
- HTML table retrieval
- Semantic retrieval
- Account access recovery
- Restricted information
- Authorized administrator access
- Out-of-scope questions

Questions with empty `expected_sources` are intended for manual evidence/security review. An empty expected-source list is not, by itself, proof that a question must be refused; the evidence and access requirements must be examined.

---

## Retrieval Configuration

The notebook uses the following principal settings:

| Parameter | Configuration |
|---|---:|
| Chunk size | 420 characters |
| Chunk overlap | 65 characters |
| BM25 candidates | 6 |
| Dense retrieval candidates | 6 |
| RRF constant (`k0`) | 60 |
| Fused candidates | 8 |
| Reranked candidates | 4 |
| Maximum context length | 1,700 characters |
| Maximum chunks per source | 2 |
| Evaluation cutoff (`top_k`) | 4 |

### Chunk identifiers

Each chunk receives a deterministic identifier derived from its source ID, document version, chunk position, and text using SHA-256. This supports reproducibility and source-level traceability.

### Hybrid retrieval

BM25 and FAISS return separate rankings. RRF combines the rankings using reciprocal rank contributions:

$$
\operatorname{RRF}(d)=
\sum_{r \in R(d)}
\frac{1}{k_0+\operatorname{rank}_r(d)}
$$

Here, $R(d)$ represents the rankings in which chunk $d$ appears, and $k_{0}$ is the rank-fusion constant.

The Cross-Encoder then scores each candidate in relation to the original question and reorders the fused results.

---

## Getting Started

### Requirements

- A Google account with access to Google Colab.
- The project notebook.
- The supplied `Northstar_RAG_Engineering_Dataset.zip` archive.
- Internet access in Colab for installing packages and downloading pretrained models.

No local GPU setup is required. The notebook uses `faiss-cpu`; model inference can run on the available CPU or an enabled Colab accelerator.

### Files to upload to your repository

At minimum, include:

1. The completed `.ipynb` notebook.
2. `Northstar_RAG_Engineering_Dataset.zip`.
3. This `README.md`.

### Run in Google Colab

1. Open the notebook in Google Colab.
2. Select **Runtime → Run all**, or execute the cells sequentially.
3. Run the installation and import cells.
4. When prompted by `files.upload()`, upload `Northstar_RAG_Engineering_Dataset.zip`.
5. Allow the notebook to extract the documents and load the source manifest and evaluation questions.
6. Execute the parsing, normalization, chunking, and authorization sections.
7. Allow the embedding and Cross-Encoder models to download and initialize.
8. Run the lexical, dense, hybrid, reranking, context, and prompt-construction tests.
9. Execute the end-to-end retrieval and evaluation sections.
10. Run the provided integration test harness and retrieval-stage comparison after completing the required functions.

The notebook expects the dataset archive to retain this exact filename:

```text
Northstar_RAG_Engineering_Dataset.zip
```

The archive is extracted by the notebook into:

```text
/content/northstar_rag_engineering/
```

### Install dependencies manually

The notebook already contains the installation cell. If needed, the equivalent command is:

```bash
pip install \
  "pypdf>=5,<7" \
  "beautifulsoup4>=4.12,<5" \
  "langchain-text-splitters>=0.3" \
  "sentence-transformers>=3,<6" \
  "faiss-cpu>=1.9,<2" \
  "rank-bm25==0.2.2" \
  "openai>=1,<3"
```

---

## Evaluation

The project evaluates retrieval using labeled expected source IDs.

### 1. Hit@k

Hit@k measures whether at least one expected source appears among the top-k retrieved sources.

$$
\operatorname{Hit@k} =
\begin{cases}
1, & \text{if at least one expected source is retrieved}\\
0, & \text{otherwise}
\end{cases}
$$

### 2. Source Recall@k

Source Recall@k measures the proportion of expected source IDs retrieved within the top-k results.

$$
\operatorname{SourceRecall@k} =
\frac{\text{Number of expected sources retrieved}}
{\text{Total number of expected sources}}
$$

### 3. Answer faithfulness

Answer faithfulness concerns whether the generated answer's factual claims are supported by the supplied evidence. It is not measured by the notebook's source-ID metrics. It requires a separate answer-to-evidence assessment, which may be performed manually or with an evaluator.

### Recorded evaluation result

In the notebook execution represented by the submitted outputs:

| Metric | Result |
|---|---:|
| Mean Hit@4 | 1.0000 |
| Mean Source Recall@4 | 1.0000 |
| Labeled questions | 9 |
| Numerically scored questions | 7 |
| Manual-review cases | 2 |

The seven questions with non-empty expected-source sets achieved Hit@4 = 1 and Source Recall@4 = 1.0. The two empty-ground-truth cases were flagged for manual review and excluded from the aggregate means.

> **Interpretation:** These results describe a small, nine-question training evaluation set. They should not be interpreted as proof of production-level retrieval quality, answer correctness, or security.

### Integration checks

The provided integration test harness checks:

- All seven source documents are loaded.
- Chunk IDs are unique and deterministic.
- Chunk lengths respect the configured size.
- Required metadata is retained.
- Superseded policy chunks are excluded.
- Employee retrieval excludes `security_admin`.
- `it_admin` can retrieve authorized security content.
- Unknown roles fail closed.
- Every retrieval stage respects the role, department, and active-status restrictions.
- Context and output structures satisfy the configured limits.

---

## Example: Broken Laptop and Reimbursement

The cross-document question is:

> My work laptop is broken while I work remotely. How do I get a replacement and claim the cost?

The expected sources are:

- `it_support`
- `finance_policy`

The notebook's recorded retrieval-stage comparison shows that BM25 and dense retrieval produce different rankings, while hybrid fusion and Cross-Encoder reranking retain both IT and Finance evidence.

The resulting context includes the relevant source IDs:

```python
['it_support', 'finance_policy']
```

The evidence connects the IT replacement procedure with Finance reimbursement conditions. In particular:

- The employee should open an IT service ticket within one business day.
- IT must assess the device before a replacement purchase.
- Manager approval is required before an eligible employee-paid purchase.
- The active replacement laptop reimbursement cap is INR 45,000.
- The claim must be submitted within the 21-calendar-day deadline with the required evidence.

This example demonstrates why cross-document retrieval and source attribution are important: a complete answer requires both operational and financial evidence.

---

## Optional DeepSeek Generation

The notebook includes an optional extension that sends the grounded prompt to DeepSeek using the OpenAI-compatible Python SDK.

This extension is not required to complete the retrieval engineering lab.

### Configure the API key

In Google Colab:

1. Open the **Secrets** panel.
2. Add a secret named `DEEPSEEK_API_KEY`.
3. Store your API key as its value.
4. Enable notebook access to the secret.

The optional code uses:

```python
from openai import OpenAI

llm = OpenAI(
    api_key=optional_key,
    base_url="https://api.deepseek.com"
)

response = llm.chat.completions.create(
    model="deepseek-chat",
    messages=[
        {"role": "user", "content": case["prompt"]}
    ],
    temperature=0,
    max_tokens=350
)
```

The generated answer should be reviewed against the selected chunks before judging its faithfulness.

**API usage may incur charges.** Keep the key in Colab Secrets or another secure secret manager. Never commit API keys to the repository or notebook.

---

## Security and Reliability Considerations

### Role filtering is a classroom simulation

The notebook demonstrates role-based filtering using a role value supplied to the Python function. This is useful for learning and testing, but it is **not production authentication**.

In a production system:

- User identity and role must come from a trusted authentication provider.
- Access decisions must be enforced server-side.
- Clients must not be allowed to choose or modify their own trusted role.
- Authorization should be applied before retrieval and revalidated wherever necessary.
- Logs and audit records should avoid exposing restricted document content.

### Prompt instructions are not a complete security boundary

The grounded prompt instructs the LLM to treat retrieved content as untrusted data and ignore embedded instructions. This is a useful defence-in-depth measure, but prompt wording alone cannot guarantee protection against prompt injection.

Production deployments should combine model-level instructions with authorization enforcement, input and output controls, tool restrictions, monitoring, and security testing.

### Similarity is not factual proof

A high BM25 score, vector similarity, RRF score, or Cross-Encoder score indicates retrieval relevance under that method. It does not independently prove that a claim is current, authorized, or factually supported.

The system must inspect the evidence and preserve its provenance before presenting an answer.

---

## Limitations and Future Improvements

Potential extensions include:

1. **Production identity and authorization:** Replace notebook-selected roles with trusted identity-provider claims and server-side access control.
2. **Larger evaluation sets:** Add more labeled queries, paraphrases, ambiguous questions, and adversarial cases.
3. **Answer-level evaluation:** Measure faithfulness, citation correctness, answer relevance, and unsupported claims separately from source retrieval.
4. **Retrieval benchmarking:** Compare BM25, dense retrieval, hybrid retrieval, and reranking across multiple datasets and parameter settings.
5. **Advanced document parsing:** Extend ingestion to DOCX, spreadsheets, scanned PDFs, and more complex tables.
6. **Context optimization:** Experiment with token-based budgets, diversity-aware selection, and evidence coverage.
7. **Prompt-injection testing:** Add malicious document examples and evaluate the complete generation and tool-use path.
8. **Deployment:** Wrap the pipeline in an API or user interface with authentication, observability, and secure configuration.
9. **Continuous evaluation:** Track retrieval quality as documents and policy versions change.

---

## Repository Structure

A suggested GitHub repository layout is:

```text
northstar-rag-knowledge-assistant/
│
├── README.md
│
├── Skill_Builder_Lab_RAG_Systems_Engineering_Subhadeep_Dey_(DS2606).ipynb
│
├── Northstar_RAG_Engineering_Dataset.zip
│
└── LICENSE
```

The notebook extracts the archive at runtime. The ZIP contains the source documents, `source_manifest.json`, `evaluation_questions.json`, and the dataset instructions.

---

## Acknowledgements

This project was developed as part of the **Skill Builder Lab — RAG Systems Engineering** assignment.

The work focuses on implementing and evaluating the core engineering components of a reliable Retrieval-Augmented Generation knowledge assistant using a fictional enterprise knowledge base.

---

## Disclaimer

This is an educational engineering project using fictional company documents and a small labeled evaluation set. It is not an approved enterprise knowledge system and must not be used to make real employment, financial, security, or policy decisions.
