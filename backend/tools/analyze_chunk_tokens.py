"""Measure token counts before truncation for the locally uploaded PDFs."""
from collections import Counter
from pathlib import Path
import json

from app.services.chunker import create_chunks_from_pages, limit_chunks_to_model_tokens
from app.services.embeddings import get_embedding_model
from app.services.pdf_extractor import extract_text_from_pdf

model = get_embedding_model()
pdf_dir = Path(__file__).resolve().parents[1] / 'app' / 'data' / 'pdfs'
totals = Counter()
results = []
for path in sorted(pdf_dir.glob('*.pdf')):
    pages = extract_text_from_pdf(path)['pages']
    chunks = create_chunks_from_pages(pages, chunk_size=1000, overlap=150)
    lengths = [len(model.tokenizer(c['text'], truncation=False)['input_ids']) for c in chunks]
    exceeds = sum(length > model.max_seq_length for length in lengths)
    bounded = limit_chunks_to_model_tokens(chunks, model.tokenizer, model.max_seq_length)
    bounded_lengths = [len(model.tokenizer(c['text'], truncation=False)['input_ids']) for c in bounded]
    totals.update({'chunks': len(lengths), 'over_limit': exceeds})
    results.append({'filename': path.name, 'chunks': len(lengths), 'over_limit': exceeds,
                    'min_tokens': min(lengths, default=0), 'max_tokens': max(lengths, default=0),
                    'bounded_chunks': len(bounded_lengths),
                    'bounded_over_limit': sum(n > model.max_seq_length for n in bounded_lengths),
                    'bounded_max_tokens': max(bounded_lengths, default=0)})
print(json.dumps({'model': model.max_seq_length, 'device': str(model.device),
                  'totals': dict(totals), 'documents': results}, ensure_ascii=False, indent=2))
