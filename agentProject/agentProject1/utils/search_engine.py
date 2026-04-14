from typing import List, Dict
import logging

# 设置日志
logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

logger.info("utils.search_engine module loading started...")

# 定义一个简单的Document类
class Document:
    def __init__(self, page_content, metadata):
        self.page_content = page_content
        self.metadata = metadata

# 定义一个简单的Chroma类
class Chroma:
    def __init__(self, persist_directory, embedding_function):
        self.persist_directory = persist_directory
        self.embedding_function = embedding_function
        logger.info(f"Chroma initialized with persist_directory: {persist_directory}")
    
    def add_documents(self, documents):
        logger.info(f"Adding {len(documents)} documents to Chroma")
        return [f"doc_{i}" for i in range(len(documents))]
    
    def similarity_search(self, query, k=3):
        logger.info(f"Performing similarity search for query: {query}")
        return []
    
    def get(self, where):
        logger.info(f"Getting documents where {where}")
        return {"ids": []}
    
    def delete(self, ids=None, where=None):
        logger.info(f"Deleting documents with ids={ids} or where={where}")
        return None

# 定义一个简单的RecursiveCharacterTextSplitter类
class RecursiveCharacterTextSplitter:
    def __init__(self, chunk_size, chunk_overlap):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        logger.info(f"RecursiveCharacterTextSplitter initialized with chunk_size={chunk_size}, chunk_overlap={chunk_overlap}")
    
    def split_text(self, text):
        chunks = []
        start = 0
        while start < len(text):
            end = start + self.chunk_size
            chunks.append(text[start:end])
            start = end - self.chunk_overlap
        return chunks

# 定义一个简单的嵌入函数类
class MockEmbeddings:
    def __init__(self):
        logger.info("MockEmbeddings initialized")
    
    def embed_query(self, text):
        logger.info(f"Embedding query: {text}")
        return [0.1] * 384  # 返回一个简单的向量
    
    def embed_documents(self, texts):
        logger.info(f"Embedding {len(texts)} documents")
        return [[0.1] * 384 for _ in texts]  # 返回简单的向量列表

# 定义一个简单的SearchEngine类
class SearchEngine:
    def __init__(self, persist_directory: str = "./chroma_db"):
        logger.info("SearchEngine initialization started...")
        
        self.persist_directory = persist_directory
        self.embeddings = MockEmbeddings()
        self.text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=100)
        self.vectorstore = Chroma(persist_directory=persist_directory, embedding_function=self.embeddings)
        
        logger.info("SearchEngine initialization completed successfully!")
    
    def add_document(self, filename: str, chunks: List[Dict]) -> None:
        logger.info(f"Adding document {filename} with {len(chunks)} chunks")
        try:
            # 将字典格式的chunks转换为Document对象
            documents = []
            for chunk in chunks:
                doc = Document(
                    page_content=chunk["page_content"],
                    metadata=chunk["metadata"]
                )
                documents.append(doc)
            
            # 添加到向量数据库
            self.vectorstore.add_documents(documents)
            logger.info(f"Document {filename} added successfully")
        except Exception as e:
            logger.error(f"Error adding document {filename}: {e}")
            import traceback
            traceback.print_exc()
    
    def search(self, query: str, k: int = 3) -> List[Dict]:
        logger.info(f"Searching for query: {query}")
        try:
            results = self.vectorstore.similarity_search(query, k=k)
            # 将Document对象转换为字典格式
            return [
                {
                    "page_content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in results
            ]
        except Exception as e:
            logger.error(f"Error searching for query {query}: {e}")
            import traceback
            traceback.print_exc()
            return []
    
    def add_text(self, text: str, metadata: Dict) -> None:
        logger.info(f"Adding text with metadata: {metadata}")
        try:
            # 分割文本
            chunks = self.text_splitter.split_text(text)
            
            # 创建Document对象
            documents = []
            for i, chunk in enumerate(chunks):
                doc_metadata = metadata.copy()
                doc_metadata["chunk_id"] = i
                doc_metadata["total_chunks"] = len(chunks)
                
                doc = Document(
                    page_content=chunk,
                    metadata=doc_metadata
                )
                documents.append(doc)
            
            # 添加到向量数据库
            self.vectorstore.add_documents(documents)
            logger.info(f"Text added successfully with {len(chunks)} chunks")
        except Exception as e:
            logger.error(f"Error adding text: {e}")
            import traceback
            traceback.print_exc()
    
    def delete_document(self, filename: str) -> None:
        logger.info(f"Deleting document {filename}")
        try:
            # 获取所有相关文档
            result = self.vectorstore.get(where={"source": filename})
            
            # 删除文档
            if result and "ids" in result and result["ids"]:
                self.vectorstore.delete(ids=result["ids"])
                logger.info(f"Document {filename} deleted successfully")
            else:
                logger.warning(f"No documents found for filename: {filename}")
        except Exception as e:
            logger.error(f"Error deleting document {filename}: {e}")
            import traceback
            traceback.print_exc()

logger.info("utils.search_engine module loading completed successfully!")