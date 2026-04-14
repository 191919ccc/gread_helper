from langchain_huggingface import HuggingFaceEmbeddings
import torch

print("Testing HuggingFaceEmbeddings with all-MiniLM-L6-v2...")
try:
    # 尝试加载模型
    embeddings = HuggingFaceEmbeddings(
        model_name="sentence-transformers/all-MiniLM-L6-v2",
        model_kwargs={'device': 'cpu'} if not torch.cuda.is_available() else {'device': 'cuda'}
    )
    print("Model loaded successfully!")
    
    # 测试模型功能
    text = "This is a test sentence"
    vector = embeddings.embed_query(text)
    print(f"Generated embedding of length: {len(vector)}")
    print("Test completed successfully!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()