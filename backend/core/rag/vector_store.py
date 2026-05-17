from typing import List, Dict, Any, Optional, Tuple
import numpy as np
import json
import os
import chromadb
from chromadb.config import Settings as ChromaSettings
import faiss

from ...config import settings
from .embeddings import get_embedding_service


class VectorStoreManager:
    """Manages vector storage and retrieval for assessments."""
    
    def __init__(self):
        self.embedding_service = get_embedding_service()
        self.store_type = settings.VECTOR_STORE_TYPE
        self.chroma_client = None
        self.collection = None
        self.faiss_index = None
        self.assessments = []
        self.assessment_ids = []
        
        self._initialize()
        
    def _initialize(self):
        """Initialize the appropriate vector store."""
        if self.store_type == "chromadb":
            self._init_chromadb()
        else:
            self._init_faiss()
            
    def _init_chromadb(self):
        """Initialize ChromaDB."""
        os.makedirs(settings.CHROMA_PERSIST_DIR, exist_ok=True)
        self.chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_PERSIST_DIR,
            settings=ChromaSettings(anonymized_telemetry=False)
        )
        
        # Get or create collection
        try:
            self.collection = self.chroma_client.get_collection("assessments")
        except:
            self.collection = self.chroma_client.create_collection(
                name="assessments",
                metadata={"hnsw:space": "cosine"}
            )
            
    def _init_faiss(self):
        """Initialize FAISS index."""
        os.makedirs(os.path.dirname(settings.FAISS_INDEX_PATH), exist_ok=True)
        dimension = settings.EMBEDDING_DIMENSION
        self.faiss_index = faiss.IndexFlatIP(dimension)  # Inner product for cosine similarity
        self.load_faiss_index()
        
    def load_faiss_index(self):
        """Load existing FAISS index if available."""
        if os.path.exists(settings.FAISS_INDEX_PATH):
            self.faiss_index = faiss.read_index(settings.FAISS_INDEX_PATH)
            # Also load assessments mapping
            mapping_path = settings.FAISS_INDEX_PATH + ".json"
            if os.path.exists(mapping_path):
                with open(mapping_path, 'r') as f:
                    data = json.load(f)
                    self.assessments = data['assessments']
                    self.assessment_ids = data['ids']
                    
    def save_faiss_index(self):
        """Save FAISS index to disk."""
        faiss.write_index(self.faiss_index, settings.FAISS_INDEX_PATH)
        mapping_path = settings.FAISS_INDEX_PATH + ".json"
        with open(mapping_path, 'w') as f:
            json.dump({
                'assessments': self.assessments,
                'ids': self.assessment_ids
            }, f)
            
    def add_assessments(self, assessments: List[Dict[str, Any]]):
        """Add assessments to vector store."""
        if not assessments:
            return
            
        embeddings = []
        for assessment in assessments:
            embedding = self.embedding_service.encode_assessment(assessment)
            embeddings.append(embedding.tolist())
            
        if self.store_type == "chromadb":
            ids = [f"assessment_{i}" for i in range(len(assessments))]
            documents = [a.get('description', '') for a in assessments]
            metadatas = [
                {
                    'name': a.get('name', ''),
                    'test_type': a.get('test_type', ''),
                    'skills': ','.join(a.get('skills', [])),
                    'duration': a.get('duration', 0)
                }
                for a in assessments
            ]
            
            self.collection.add(
                ids=ids,
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas
            )
        else:
            # FAISS
            embeddings_array = np.array(embeddings).astype('float32')
            self.faiss_index.add(embeddings_array)
            self.assessments.extend(assessments)
            self.assessment_ids.extend([a.get('id') for a in assessments])
            self.save_faiss_index()
            
    def search(
        self, 
        query: str, 
        k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Search for similar assessments."""
        query_embedding = self.embedding_service.encode_query(query)
        
        if self.store_type == "chromadb":
            return self._search_chromadb(query_embedding, k, filters)
        else:
            return self._search_faiss(query_embedding, k, filters)
            
    def _search_chromadb(
        self, 
        query_embedding: np.ndarray, 
        k: int,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Search using ChromaDB."""
        where_filter = None
        if filters:
            where_filter = {}
            if 'test_type' in filters:
                where_filter['test_type'] = filters['test_type']
            if 'min_duration' in filters:
                where_filter['duration'] = {'$gte': filters['min_duration']}
            if 'skills' in filters and filters['skills']:
                # This is simplified; ChromaDB doesn't support complex array queries well
                pass
                
        results = self.collection.query(
            query_embeddings=[query_embedding.tolist()],
            n_results=k,
            where=where_filter
        )
        
        assessments = []
        if results['ids'] and results['ids'][0]:
            for i, idx in enumerate(results['ids'][0]):
                assessment = {
                    'id': idx,
                    'name': results['metadatas'][0][i].get('name', ''),
                    'description': results['documents'][0][i] if results['documents'] else '',
                    'test_type': results['metadatas'][0][i].get('test_type', ''),
                    'skills': results['metadatas'][0][i].get('skills', '').split(','),
                    'duration': results['metadatas'][0][i].get('duration', 0)
                }
                score = 1 - results['distances'][0][i] if results.get('distances') else 0.5
                assessments.append((assessment, score))
                
        return assessments
        
    def _search_faiss(
        self, 
        query_embedding: np.ndarray, 
        k: int,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Tuple[Dict[str, Any], float]]:
        """Search using FAISS."""
        query_vector = np.array([query_embedding]).astype('float32')
        similarities, indices = self.faiss_index.search(query_vector, min(k, len(self.assessments)))
        
        results = []
        for i, idx in enumerate(indices[0]):
            if idx >= 0 and idx < len(self.assessments):
                assessment = self.assessments[idx]
                score = float(similarities[0][i])
                
                # Apply filters
                if filters:
                    if 'test_type' in filters and assessment.get('test_type') != filters['test_type']:
                        continue
                    if 'min_duration' in filters and assessment.get('duration', 0) < filters['min_duration']:
                        continue
                        
                results.append((assessment, score))
                
        return results[:k]
    
    def get_assessment_by_id(self, assessment_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve an assessment by its ID."""
        for assessment in self.assessments:
            if assessment.get('id') == assessment_id:
                return assessment
        return None


# Singleton instance
_vector_store = None

def get_vector_store() -> VectorStoreManager:
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStoreManager()
    return _vector_store