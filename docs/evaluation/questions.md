# Zestaw 30 pytań testowych

Zestaw zawiera 20 pytań z odpowiedzią (10 po polsku i 10 po angielsku) oraz 10 pytań bez odpowiedzi (po 5 w każdym języku). Numery stron to fizyczne strony PDF liczone od 1, tak jak w aplikacji.

Wskazane fragmenty są wzorcowymi przykładami, a niekoniecznie jedynymi fragmentami zawierającymi poprawną odpowiedź. Przed oceną uznaj również inne źródła, które rzeczywiście potwierdzają odpowiedź. Oryginalne fragmenty poniżej podano po normalizacji końców wierszy i wyrazów przeniesionych w PDF.

Pytania Q21–Q30 zawierają fikcyjne nazwy zbiorów lub eksperymentów. Przeszukano tekst wszystkich 10 PDF-ów i nie znaleziono tych nazw. Są to kontrolowane przypadki braku informacji, a nie dowód braku dowolnej parafrazy w całym korpusie. Testuj je na całym zbiorze.

## Pytania z odpowiedzią

### Q01 (PL)

**Pytanie:** Jaką rolę pełnią pamięć parametryczna i nieparametryczna w modelu RAG opisanym przez Lewisa i współautorów?

**Odpowiedź wzorcowa:** Pamięcią parametryczną jest model sekwencja-sekwencja, a nieparametryczną — indeks wektorowy Wikipedii przeszukiwany przez model wyszukujący.

**Dokument:** `arxiv-2005.11401.pdf` — strona PDF **2**.

**Fragment źródłowy:** „parametric memory is a pre-trained seq2seq transformer” … „non-parametric memory is a dense vector index of Wikipedia”

### Q02 (EN)

**Pytanie:** Which retriever is used in the original RAG model described by Lewis and colleagues?

**Odpowiedź wzorcowa:** Dense Passage Retriever (DPR).

**Dokument:** `arxiv-2005.11401.pdf` — strona PDF **2**.

**Fragment źródłowy:** „Dense Passage Retriever [26], henceforth DPR”

### Q03 (PL)

**Pytanie:** Jak położenie istotnej informacji w długim kontekście wpływało na wyniki modeli w pracy Lost in the Middle?

**Odpowiedź wzorcowa:** W badanych modelach wyniki były często lepsze, gdy istotna informacja znajdowała się na początku lub końcu kontekstu, i gorsze, gdy była w środku.

**Dokument:** `arxiv-2307.03172.pdf` — strona PDF **1**.

**Fragment źródłowy:** „the beginning or end of the input context” … „in the middle of long contexts”

### Q04 (EN)

**Pytanie:** What type of input was used in the synthetic key-value retrieval task in Lost in the Middle?

**Odpowiedź wzorcowa:** A collection of JSON-formatted key-value pairs; the model had to return the value for a specified key.

**Dokument:** `arxiv-2307.03172.pdf` — strona PDF **2**.

**Fragment źródłowy:** „JSON-formatted key-value pairs” … „return the value associated with a specific key”

### Q05 (PL)

**Pytanie:** Czy metryki Ragas wymagają ręcznie przygotowanych odpowiedzi wzorcowych według opisu autorów?

**Odpowiedź wzorcowa:** Nie. Autorzy przedstawiają metryki jako umożliwiające ocenę bez konieczności korzystania z ludzkich adnotacji wzorcowych.

**Dokument:** `arxiv-2309.15217.pdf` — strona PDF **1**.

**Fragment źródłowy:** „without having to rely on ground truth human annotations”

### Q06 (EN)

**Pytanie:** Which two RAG development frameworks does the Ragas paper mention integrating with?

**Odpowiedź wzorcowa:** LlamaIndex and LangChain.

**Dokument:** `arxiv-2309.15217.pdf` — strona PDF **2**.

**Fragment źródłowy:** „integration with both llama-index and Langchain”

### Q07 (PL)

**Pytanie:** Jak nazywają się specjalne tokeny wykorzystywane przez Self-RAG do refleksji nad generowaniem?

**Odpowiedź wzorcowa:** Tokeny refleksji, czyli reflection tokens.

**Dokument:** `arxiv-2310.11511.pdf` — strona PDF **1**.

**Fragment źródłowy:** „special tokens, called reflection tokens”

### Q08 (EN)

**Pytanie:** How does Self-RAG make its generated segments easier to verify?

**Odpowiedź wzorcowa:** It provides citations for each segment together with a self-assessment of whether the passage supports the output.

**Dokument:** `arxiv-2310.11511.pdf` — strona PDF **2**.

**Fragment źródłowy:** „provides citations for each segment” … „whether the output is supported by the passage”

### Q09 (PL)

**Pytanie:** Jakie trzy podstawowe czynności obejmuje PaperQA według autorów?

**Odpowiedź wzorcowa:** Wyszukiwanie odpowiednich publikacji, zbieranie tekstu z tych publikacji oraz generowanie odpowiedzi z odwołaniami.

**Dokument:** `arxiv-2312.07559.pdf` — strona PDF **2**.

**Fragment źródłowy:** „finding papers relevant to the given question” … „gathering text from those papers” … „generating an answer with references”

### Q10 (EN)

**Pytanie:** What does the LitQA benchmark require beyond answering a question from existing model knowledge?

**Odpowiedź wzorcowa:** Retrieval and synthesis of information from full-text scientific papers.

**Dokument:** `arxiv-2312.07559.pdf` — strona PDF **1**.

**Fragment źródłowy:** „requires retrieval and synthesis of information from full-text scientific papers”

### Q11 (PL)

**Pytanie:** Jakie dwa główne etapy części wyszukującej RAG wskazano w przeglądzie Evaluation of Retrieval-Augmented Generation?

**Odpowiedź wzorcowa:** Indeksowanie i wyszukiwanie.

**Dokument:** `arxiv-2405.07437.pdf` — strona PDF **2**.

**Fragment źródłowy:** „two main phases, indexing and searching”

### Q12 (EN)

**Pytanie:** Name two evaluation aspects discussed in Evaluation of Retrieval-Augmented Generation: A Survey.

**Odpowiedź wzorcowa:** Examples include accuracy and faithfulness; relevance is another aspect discussed.

**Dokument:** `arxiv-2405.07437.pdf` — strona PDF **1**.

**Fragment źródłowy:** „relevance, accuracy, and faithfulness”

### Q13 (PL)

**Pytanie:** Jakie trzy grupy metryk opisano w pracy RAGChecker?

**Odpowiedź wzorcowa:** Metryki ogólne, diagnostyczne metryki modułu wyszukującego oraz diagnostyczne metryki modułu generującego.

**Dokument:** `arxiv-2408.08067.pdf` — strona PDF **2**.

**Fragment źródłowy:** „Overall Metrics” … „Diagnostic Retriever Metrics” … „Diagnostic Generator Metrics”

### Q14 (EN)

**Pytanie:** How many RAG systems did the authors evaluate using RAGChecker?

**Odpowiedź wzorcowa:** Eight RAG systems.

**Dokument:** `arxiv-2408.08067.pdf` — strona PDF **1**.

**Fragment źródłowy:** „evaluate 8 RAG systems”

### Q15 (PL)

**Pytanie:** Z ilu publikacji naukowych według autorów OpenScholar wyszukuje odpowiednie fragmenty?

**Odpowiedź wzorcowa:** Z 45 milionów publikacji o otwartym dostępie.

**Dokument:** `arxiv-2411.14199.pdf` — strona PDF **1**.

**Fragment źródłowy:** „45 million open-access papers”

### Q16 (EN)

**Pytanie:** How many expert-written queries and long-form answers are reported for ScholarQABench in the OpenScholar abstract?

**Odpowiedź wzorcowa:** 2,967 expert-written queries and 208 long-form answers.

**Dokument:** `arxiv-2411.14199.pdf` — strona PDF **1**.

**Fragment źródłowy:** „2,967 expert-written queries and 208 long-form answers”

### Q17 (PL)

**Pytanie:** Ilu współpracujących agentów wykorzystuje system SQuAI?

**Odpowiedź wzorcowa:** Czterech współpracujących agentów.

**Dokument:** `arxiv-2510.15682.pdf` — strona PDF **1**.

**Fragment źródłowy:** „SQuAI employs four collaborative agents”

### Q18 (EN)

**Pytanie:** How many question-answer-evidence triplets are included in the benchmark released with SQuAI?

**Odpowiedź wzorcowa:** 1,000 scientific question-answer-evidence triplets.

**Dokument:** `arxiv-2510.15682.pdf` — strona PDF **1**.

**Fragment źródłowy:** „benchmark of 1,000 scientific question–answer–evidence triplets”

### Q19 (PL)

**Pytanie:** W jakich kierunkach SciRAG analizuje powiązania w grafie cytowań?

**Odpowiedź wzorcowa:** Śledzi ścieżki cytowań zarówno w przód, jak i wstecz.

**Dokument:** `arxiv-2511.14362.pdf` — strona PDF **2**.

**Fragment źródłowy:** „forward and backward citation paths”

### Q20 (EN)

**Pytanie:** Which two evidence-gathering strategies can SciRAG's adaptive retrieval switch between?

**Odpowiedź wzorcowa:** Sequential exploration and parallel retrieval.

**Dokument:** `arxiv-2511.14362.pdf` — strona PDF **2**.

**Fragment źródłowy:** „sequential exploration” … „parallel retrieval”

## Pytania bez odpowiedzi w zbiorze

### Q21 (PL)

**Pytanie:** Jaki wynik F1 uzyskał PaperQA na zbiorze BursztynQA-731?

**Odpowiedź wzorcowa:** Brak wystarczających informacji w zbiorze dokumentów.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q22 (EN)

**Pytanie:** What accuracy did Self-RAG report on the AmberFacts-482 benchmark?

**Odpowiedź wzorcowa:** There is not enough information in the document collection.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q23 (PL)

**Pytanie:** Jaką liczbę artykułów zawierał korpus WislaPapers-647 wykorzystany w badaniu OpenScholar?

**Odpowiedź wzorcowa:** Brak wystarczających informacji w zbiorze dokumentów.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q24 (EN)

**Pytanie:** What was RAGChecker's recall on the fictional CedarRAG-518 dataset?

**Odpowiedź wzorcowa:** There is not enough information in the document collection.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q25 (PL)

**Pytanie:** Jaką medianę czasu odpowiedzi uzyskał SQuAI w eksperymencie TatryLatency-392?

**Odpowiedź wzorcowa:** Brak wystarczających informacji w zbiorze dokumentów.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q26 (EN)

**Pytanie:** What is the citation accuracy of SciRAG on the BlueHeron-864 test set?

**Odpowiedź wzorcowa:** There is not enough information in the document collection.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q27 (PL)

**Pytanie:** Jaką wartość MRR otrzymał model RAG dla zbioru MazuryRetrieval-274?

**Odpowiedź wzorcowa:** Brak wystarczających informacji w zbiorze dokumentów.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q28 (EN)

**Pytanie:** How many participants annotated the SilverBirch-936 evaluation dataset used in the Ragas study?

**Odpowiedź wzorcowa:** There is not enough information in the document collection.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q29 (PL)

**Pytanie:** Jaką liczbę pytań wielodokumentowych obejmuje zbiór HeliosQA-593 opisany w Lost in the Middle?

**Odpowiedź wzorcowa:** Brak wystarczających informacji w zbiorze dokumentów.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.

### Q30 (EN)

**Pytanie:** What is the measured indexing time for the CoralArchive-416 collection in the RAG evaluation survey?

**Odpowiedź wzorcowa:** There is not enough information in the document collection.

**Dokument, strona i fragment:** brak — pytanie dotyczy informacji niewystępującej w zbiorze.
