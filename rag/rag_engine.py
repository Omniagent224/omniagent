"""
rag/rag_engine.py
=================
RAG (Retrieval-Augmented Generation) motoru.
ChromaDB kullanarak ürün dokümanlarını vektör olarak saklar
ve benzerlik araması ile ilgili dokümanları bulur.
"""

import os
import chromadb
from chromadb.utils import embedding_functions
from pathlib import Path

# Dokümanların bulunduğu klasör
DOCS_DIR = Path(__file__).parent.parent / "data" / "docs"
# ChromaDB'nin verilerini kaydedeceği klasör
CHROMA_DIR = Path(__file__).parent.parent / "data" / "chroma_db"


def get_chroma_client():
    """ChromaDB istemcisi döner (disk tabanlı, kalıcı)."""
    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    return client


def get_collection():
    """
    'omniagent_docs' koleksiyonunu döner.
    Embedding için sentence-transformers kullanır (ücretsiz, offline çalışır).
    """
    client = get_chroma_client()
    # --- DEĞİŞİKLİK BURADA BAŞLIYOR ---
    # Bu dosyanın (rag_engine.py) bulunduğu yer: .../omniagent/rag/
    # Bir üst klasöre çıkıp (parent) models'e ulaşıyoruz
    base_dir = Path(__file__).parent.parent
    model_path = str(base_dir / "models" / "paraphrase-multilingual")

    print(f"🔄 Model yükleniyor: {model_path}")  # Kontrol için yolu yazdıralım

    ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name=model_path
    )
    # --- DEĞİŞİKLİK BURADA BİTİYOR ---
    collection = client.get_or_create_collection(
        name="omniagent_docs",
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"}
    )
    return collection


def load_documents_to_db():
    """
    data/docs/ klasöründeki tüm .txt dosyalarını okur
    ve ChromaDB'ye ekler. Zaten ekliyse atlar.
    """
    collection = get_collection()
    existing_count = collection.count()

    if existing_count > 0:
        print(f"ℹ️  ChromaDB'de {existing_count} doküman zaten var, yükleme atlandı.")
        return

    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    txt_files = list(DOCS_DIR.glob("*.txt"))

    if not txt_files:
        print("⚠️  data/docs/ klasöründe .txt dosyası bulunamadı. Önce dokümanları oluştur.")
        return

    documents = []
    metadatas = []
    ids = []

    for i, filepath in enumerate(txt_files):
        text = filepath.read_text(encoding="utf-8")
        # Uzun dokümanları parçalara böl (chunk)
        chunks = chunk_text(text, chunk_size=400, overlap=50)
        for j, chunk in enumerate(chunks):
            doc_id = f"{filepath.stem}_chunk_{j}"
            documents.append(chunk)
            metadatas.append({
                "source": filepath.name,
                "chunk_index": j,
                "category": get_category(filepath.stem)
            })
            ids.append(doc_id)

    collection.add(documents=documents, metadatas=metadatas, ids=ids)
    print(f"✅ {len(documents)} doküman parçası ChromaDB'ye yüklendi.")


def chunk_text(text: str, chunk_size: int = 400, overlap: int = 50) -> list:
    """
    Uzun metni örtüşen parçalara böler.
    chunk_size: her parçanın karakter sayısı
    overlap: parçalar arası örtüşme (bağlam kaybını önler)
    """
    chunks = []
    start = 0
    text = text.strip()
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end]
        if chunk.strip():
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks


def get_category(filename: str) -> str:
    """Dosya adından kategori tahmini yapar."""
    filename_lower = filename.lower()
    if "safran" in filename_lower:
        return "baharat"
    elif "zeytinyagi" in filename_lower or "yag" in filename_lower:
        return "sivi_yag"
    elif "bal" in filename_lower:
        return "aricik"
    elif "sebze" in filename_lower or "meyve" in filename_lower:
        return "taze_urun"
    return "genel"


def query_rag(question: str, n_results: int = 3) -> str:
    """
    Soruya en yakın doküman parçalarını bulur ve birleştirir.
    Dönen string, LLM'e context olarak verilir.
    """
    collection = get_collection()

    if collection.count() == 0:
        return "Bilgi tabanında henüz doküman yok. Lütfen önce dokümanları yükleyin."

    results = collection.query(
        query_texts=[question],
        n_results=min(n_results, collection.count())
    )

    if not results["documents"] or not results["documents"][0]:
        return "İlgili bilgi bulunamadı."

    # Bulunan parçaları birleştir
    context_parts = []
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        source = meta.get("source", "bilinmeyen")
        context_parts.append(f"[Kaynak: {source}]\n{doc}")

    return "\n\n---\n\n".join(context_parts)


def add_document(content: str, doc_id: str, metadata: dict = None):
    """
    Programa içinden yeni doküman eklemek için.
    Örnek: add_document("Safran 0-4°C'de saklanmalıdır.", "safran_bilgi_1")
    """
    collection = get_collection()
    collection.add(
        documents=[content],
        ids=[doc_id],
        metadatas=[metadata or {}]
    )
    print(f"✅ Doküman eklendi: {doc_id}")


# ── Script olarak çalıştırılırsa ──────────────────────────────────────────────
if __name__ == "__main__":
    print("🚀 RAG motoru başlatılıyor...")
    load_documents_to_db()
    print("\n🔍 Test sorgusu: 'safranı nasıl saklarım'")
    result = query_rag("safranı nasıl saklarım")
    print(result)