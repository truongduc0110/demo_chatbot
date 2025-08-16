import os
import pandas as pd
import json
from typing import List, Dict, Any
import sys

# Kiểm tra và import dependencies
try:
    from langchain_community.embeddings import HuggingFaceEmbeddings
    from langchain_community.vectorstores import FAISS
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain.schema import Document
    from langchain_community.llms import Ollama
    from langchain.chains import RetrievalQA
    from langchain.prompts import PromptTemplate
    print("✅ Tất cả dependencies đã được import thành công!")
except ImportError as e:
    print(f"❌ Thiếu dependency: {e}")
    print("🔧 Chạy: pip install langchain langchain-community faiss-cpu sentence-transformers")
    sys.exit(1)

class DatabaseRAGChatbot:
    """Chatbot RAG cho thiết kế database schema"""
    
    def __init__(self, csv_file_path: str):
        print("🚀 Khởi tạo Database RAG Chatbot...")
        
        # Load embedding model
        print("📥 Tải embedding model...")
        self.embeddings = HuggingFaceEmbeddings(
            model_name="hiieu/halong_embedding",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        # Load LLM từ Ollama
        print("🤖 Khởi tạo Ollama LLM...")
        self.llm = Ollama(
            model="mistral",
            temperature=0.3,
            top_p=0.8,
            num_predict=2048
        )
        
        # Load và process dữ liệu
        print("📊 Xử lý dữ liệu CSV...")
        self.documents = self._load_and_process_csv(csv_file_path)
        
        # Tạo vector store
        print("🔍 Tạo vector store...")
        self.vector_store = self._create_vector_store()
        
        # Tạo retriever
        print("🔗 Tạo retriever...")
        self.retriever = self._create_retriever()
        
        print("✅ Chatbot đã sẵn sàng!")
    
    def _load_and_process_csv(self, csv_file_path: str) -> List[Document]:
        """Load và xử lý file CSV thành documents"""
        df = pd.read_csv(csv_file_path)
        documents = []
        
        for idx, row in df.iterrows():
            question = row['question']
            result_json = json.loads(row['result'])
            
            # Tạo nội dung document
            content = f"""
Câu hỏi: {question}

Tên hệ thống: {result_json['name']}
Mô tả: {result_json['desc']}

Cấu trúc bảng:
"""
            
            for table in result_json['tables']:
                content += f"\n📋 Bảng {table['name']}:\n"
                for col in table['cols']:
                    col_info = f"  - {col['name']} ({col['type']})"
                    
                    if col.get('pk'):
                        col_info += " [PRIMARY KEY]"
                    
                    if col.get('fk'):
                        fk = col['fk']
                        col_info += f" [FK -> {fk['table']}.{fk['col']}]"
                    
                    if col.get('null'):
                        col_info += " [NULLABLE]"
                    
                    content += col_info + "\n"
            
            # Thêm JSON gốc vào metadata
            doc = Document(
                page_content=content,
                metadata={
                    "question": question,
                    "system_name": result_json['name'],
                    "num_tables": len(result_json['tables']),
                    "json_result": row['result'],
                    "doc_id": idx
                }
            )
            documents.append(doc)
        
        return documents
    
    def _create_vector_store(self) -> FAISS:
        """Tạo FAISS vector store"""
        # Split documents nếu cần
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000,
            chunk_overlap=200,
            length_function=len
        )
        
        split_docs = text_splitter.split_documents(self.documents)
        
        # Tạo vector store
        vector_store = FAISS.from_documents(
            documents=split_docs,
            embedding=self.embeddings
        )
        
        return vector_store
    
    def _create_retriever(self):
        """Tạo retriever để lấy 2 ví dụ gần nhất"""
        return self.vector_store.as_retriever(
            search_type="similarity",
            search_kwargs={"k": 2}  # Luôn lấy 2 ví dụ gần nhất
        )
    
    def _generate_response_with_llm(self, question: str, similar_docs: List[Document]) -> str:
        """Sử dụng LLM với prompt để tạo response từ các ví dụ tương tự"""
        
        # Tạo context từ các document tương tự
        context = ""
        for i, doc in enumerate(similar_docs, 1):
            context += f"\nVí dụ {i}:\n{doc.page_content}\n"
            context += f"JSON Schema: {doc.metadata.get('json_result', '')}\n"
            context += "-" * 50 + "\n"
        
        # Custom prompt template
        prompt_template = f"""
Bạn là một chuyên gia thiết kế cơ sở dữ liệu. Dựa vào các ví dụ tham khảo bên dưới, hãy tạo ra một schema database hoàn toàn mới để trả lời câu hỏi của người dùng.

CÁC VÍ DỤ THAM KHẢO:
{context}

NHIỆM VỤ:
Dựa vào các ví dụ trên, hãy thiết kế một schema database mới cho câu hỏi: "{question}"

HƯỚNG DẪN:
1. BẮT BUỘC trả về JSON schema hoàn chỉnh theo format:
{{
  "name": "<Tên hệ thống phù hợp với câu hỏi>",
  "desc": "<Mô tả chi tiết hệ thống>",
  "tables": [
    {{
      "name": "<tên_bảng>",
      "cols": [
        {{"name": "<tên_cột>", "type": "<kiểu_dữ_liệu>", "pk": true}},
        {{"name": "<tên_cột>", "type": "<kiểu_dữ_liệu>", "fk": {{"table": "<bảng_tham_chiếu>", "col": "<cột_tham_chiếu>"}}}},
        {{"name": "<tên_cột>", "type": "<kiểu_dữ_liệu>", "null": true}}
      ]
    }}
  ]
}}

2. Sử dụng kiểu dữ liệu: ID, STR, TXT, TIME
3. Đảm bảo có đủ khóa chính (pk: true) và khóa ngoại (fk) hợp lý
4. CHỈ trả về JSON, không giải thích thêm

SCHEMA MỚI:
"""
        
        try:
            response = self.llm.invoke(prompt_template)
            return response
        except Exception as e:
            return f"Lỗi khi tạo schema: {str(e)}"
    
    def chat(self, question: str) -> Dict[str, Any]:
        """Chat với bot - lấy 2 ví dụ gần nhất và dùng LLM để tạo schema mới"""
        try:
            print(f"🔍 Tìm kiếm ví dụ tương tự...")
            # Lấy 2 ví dụ gần nhất từ vector store
            similar_docs = self.retriever.invoke(question)
            
            print(f"🤖 Tạo schema với LLM...")
            # Dùng LLM để tạo response từ các ví dụ
            answer = self._generate_response_with_llm(question, similar_docs)
            
            response = {
                "answer": answer,
                "source_documents": [
                    {
                        "content": doc.page_content[:200] + "...",
                        "metadata": doc.metadata
                    }
                    for doc in similar_docs
                ]
            }
            
            return response
            
        except Exception as e:
            return {
                "answer": f"Lỗi khi xử lý câu hỏi: {str(e)}",
                "source_documents": []
            }
    
    def save_vector_store(self, path: str):
        """Lưu vector store để sử dụng sau"""
        self.vector_store.save_local(path)
        print(f"✅ Đã lưu vector store tại: {path}")
    
    def load_vector_store(self, path: str):
        """Load vector store đã lưu"""
        self.vector_store = FAISS.load_local(path, self.embeddings)
        print(f"✅ Đã load vector store từ: {path}")

def main():
    """Demo chatbot"""
    print("🎯 KHỞI TẠO DATABASE RAG CHATBOT")
    print("=" * 50)
    
    try:
        # Khởi tạo chatbot
        chatbot = DatabaseRAGChatbot("database_training_data.csv")
        
        # Lưu vector store
        chatbot.save_vector_store("database_vector_store")
        
        print("\n💬 DEMO CHATBOT:")
        print("=" * 30)
        
        # Test queries
        test_questions = [
            "Tạo database cho cửa hàng bán sách với 4 bảng: sách, tác giả, khách hàng, đơn hàng"
            
        ]
        
        for i, question in enumerate(test_questions, 1):
            print(f"\n🔹 Câu hỏi {i}: {question}")
            print("-" * 40)
            
            response = chatbot.chat(question)
            print(f"🤖 Trả lời: {response['answer'][:300]}...")
            
            if response['source_documents']:
                print(f"📚 Tham khảo từ {len(response['source_documents'])} ví dụ")
        
        # Interactive mode
        print(f"\n🎮 CHẾ ĐỘ INTERACTIVE:")
        print("Nhập câu hỏi (hoặc 'exit' để thoát):")
        
        while True:
            question = input("\n💭 Bạn: ")
            if question.lower() in ['exit', 'quit', 'thoát']:
                break
            
            response = chatbot.chat(question)
            print(f"🤖 Bot: {response['answer']}")
            
            if response['source_documents']:
                print(f"📚 (Tham khảo từ {len(response['source_documents'])} ví dụ)")
    
    except Exception as e:
        print(f"❌ Lỗi: {str(e)}")
        print("\n🔧 Hướng dẫn khắc phục:")
        print("1. Cài đặt dependencies: pip install langchain faiss-cpu sentence-transformers ollama")
        print("2. Cài đặt Ollama và pull model: ollama pull mistral")
        print("3. Đảm bảo file database_training_data.csv tồn tại")

if __name__ == "__main__":
    main()
