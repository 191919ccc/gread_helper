import os
import sys
print(f"Python version: {sys.version}")
print(f"Current directory: {os.getcwd()}")
print(f"PYTHONPATH: {os.environ.get('PYTHONPATH', '')}")

print("Testing sentence-transformers directly...")
try:
    # 添加调试日志
    import logging
    logging.basicConfig(level=logging.DEBUG)
    
    # 尝试直接加载模型
    from sentence_transformers import SentenceTransformer
    print("Imported SentenceTransformer successfully!")
    
    print("Starting to load model all-MiniLM-L6-v2...")
    model = SentenceTransformer('all-MiniLM-L6-v2')
    print("Model loaded successfully!")
    
    # 测试模型功能
    text = "This is a test sentence"
    print(f"Testing model with text: {text}")
    vector = model.encode(text)
    print(f"Generated embedding of length: {len(vector)}")
    print(f"First few values of embedding: {vector[:5]}")
    print("Test completed successfully!")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
    import sys
    print(f"Exception type: {type(e).__name__}")
    print(f"Exception args: {e.args}")