import os
import pandas as pd
import json
from typing import List, Dict, Any, Tuple
import sys
import math
from collections import Counter, defaultdict
import re

# Import AI Compressor để giải nén
from ai_compressor import AIPromptCompressor

# Kiểm tra và import dependencies
try:
    from langchain.schema import Document
    from langchain_community.llms import Ollama
    import nltk
    from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
    print("✅ Tất cả dependencies đã được import thành công!")
except ImportError as e:
    print(f"❌ Thiếu dependency: {e}")
    print("🔧 Chạy: pip install langchain langchain-community nltk")
    sys.exit(1)

# Download NLTK data nếu cần
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    print("📥 Downloading NLTK punkt tokenizer...")
    nltk.download('punkt')

class BLEUScorer:
    """Class để tính BLEU score giữa các câu"""
    
    def __init__(self):
        self.smoothing = SmoothingFunction()
    
    def preprocess_text(self, text: str) -> List[str]:
        """Tiền xử lý văn bản: lowercase, loại bỏ ký tự đặc biệt, tokenize"""
        # Chuyển về lowercase
        text = text.lower()
        
        # Loại bỏ ký tự đặc biệt, giữ lại chữ cái, số và khoảng trắng
        text = re.sub(r'[^\w\s]', ' ', text)
        
        # Tokenize thành từ
        tokens = text.split()
        
        # Loại bỏ từ rỗng
        tokens = [token for token in tokens if token.strip()]
        
        return tokens
    
    def calculate_bleu_score(self, reference: str, candidate: str, weights=(0.25, 0.25, 0.25, 0.25)) -> float:
        """Tính BLEU score giữa reference và candidate"""
        try:
            ref_tokens = self.preprocess_text(reference)
            cand_tokens = self.preprocess_text(candidate)
            
            if not ref_tokens or not cand_tokens:
                return 0.0
            
            # Tính BLEU score với smoothing
            score = sentence_bleu(
                [ref_tokens], 
                cand_tokens, 
                weights=weights,
                smoothing_function=self.smoothing.method1
            )
            
            return score
        except Exception as e:
            print(f"Lỗi tính BLEU score: {e}")
            return 0.0
    
    def calculate_weighted_bleu(self, query: str, documents: List[Document]) -> List[Tuple[Document, float]]:
        """Tính BLEU score có trọng số cho query với tất cả documents - TỐI ƯU"""
        scored_docs = []
        
        # Tối ưu: Preprocess query một lần
        query_tokens = self.preprocess_text(query)
        if not query_tokens:
            return [(doc, 0.0) for doc in documents]
        
        print(f"🚀 Tính BLEU score nhanh cho {len(documents)} documents...")
        
        for i, doc in enumerate(documents):
            # Chỉ tính BLEU cho question trong metadata (nhanh nhất và chính xác nhất)
            question_score = 0.0
            if 'question' in doc.metadata:
                question_tokens = self.preprocess_text(doc.metadata['question'])
                if question_tokens:
                    try:
                        # Tính BLEU đơn giản chỉ với unigram và bigram (nhanh hơn)
                        question_score = sentence_bleu(
                            [question_tokens], 
                            query_tokens, 
                            weights=(0.7, 0.3, 0, 0),  # Chỉ unigram và bigram
                            smoothing_function=self.smoothing.method1
                        )
                    except:
                        question_score = 0.0
            
            scored_docs.append((doc, question_score))
            
            # Progress indicator mỗi 20 docs
            if (i + 1) % 20 == 0:
                print(f"  📊 Đã xử lý {i + 1}/{len(documents)} documents...")
        
        # Sắp xếp theo điểm số giảm dần
        scored_docs.sort(key=lambda x: x[1], reverse=True)
        
        return scored_docs

class DatabaseBLEURAGChatbot:
    """Chatbot RAG sử dụng BLEU score cho việc retrieval"""
    
    def __init__(self, csv_file_path: str):
        print("🚀 Khởi tạo Database BLEU RAG Chatbot...")
        
        # Khởi tạo BLEU scorer
        self.bleu_scorer = BLEUScorer()
        
        # Khởi tạo AI Compressor để giải nén JSON
        self.ai_compressor = AIPromptCompressor()
        
        # Load LLM từ Ollama
        print("🤖 Khởi tạo Ollama LLM...")
        self.llm = Ollama(
            model="mistral",
            temperature=0.3,
            top_p=0.8,
            num_predict=2048,  # Tăng lên để đủ cho JSON schema dài (≈1500 từ)
            timeout=60  # Tăng timeout vì response dài hơn
        )
        
        # Load và process dữ liệu
        print("📊 Xử lý dữ liệu CSV...")
        self.documents = self._load_and_process_csv(csv_file_path)
        
        print("✅ BLEU RAG Chatbot đã sẵn sàng!")
    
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
    
    def retrieve_with_bleu(self, query: str, k: int = 2) -> List[Document]:
        """Sử dụng BLEU score để retrieve documents tương tự nhất - TỐI ƯU"""
        total_docs = len(self.documents)
        print(f"🔍 Tìm kiếm trong {total_docs} documents...")
        
        # TỐI ƯU CỰC MẠNH: Tìm kiếm đơn giản bằng keyword matching trước
        query_lower = query.lower()
        query_words = set(query_lower.split())
        
        # Phase 1: Lọc nhanh bằng keyword matching
        candidate_docs = []
        for doc in self.documents:
            question = doc.metadata.get('question', '').lower()
            system_name = doc.metadata.get('system_name', '').lower()
            
            # Tính số từ khóp
            question_words = set(question.split())
            system_words = set(system_name.split())
            
            overlap_score = (
                len(query_words.intersection(question_words)) * 2 +  # question quan trọng hơn
                len(query_words.intersection(system_words))
            )
            
            if overlap_score > 0:  # Chỉ giữ docs có ít nhất 1 từ khớp
                candidate_docs.append((doc, overlap_score))
        
        # Sắp xếp và chỉ lấy top candidates
        candidate_docs.sort(key=lambda x: x[1], reverse=True)
        top_candidates = candidate_docs[:min(20, len(candidate_docs))]  # Chỉ tính BLEU cho top 20
        
        print(f"⚡ Lọc nhanh: {len(top_candidates)}/{total_docs} documents candidate")
        
        if not top_candidates:
            # Nếu không có candidate nào, lấy random 10 docs đầu
            top_candidates = [(doc, 0) for doc in self.documents[:10]]
        
        # Phase 2: Tính BLEU score chi tiết cho candidates
        docs_for_bleu = [doc for doc, score in top_candidates]
        scored_docs = self.bleu_scorer.calculate_weighted_bleu(query, docs_for_bleu)
        
        # Log top scores để debug
        print(f"📊 Top 5 BLEU scores:")
        for i, (doc, score) in enumerate(scored_docs[:5]):
            question = doc.metadata.get('question', 'N/A')[:50]
            print(f"  {i+1}. Score: {score:.4f} - {question}...")
        
        # Trả về top k documents
        top_docs = [doc for doc, score in scored_docs[:k]]
        
        return top_docs
    
    def _generate_response_with_llm(self, question: str, similar_docs: List[Document]) -> str:
        """Sử dụng LLM với prompt ngắn gọn để tạo response từ các ví dụ tương tự"""
        
        # Tạo context ngắn gọn từ các document tương tự  
        examples = []
        for doc in similar_docs[:1]:  # Chỉ lấy 1 ví dụ tốt nhất để prompt ngắn hơn
            examples.append(f"Q: {doc.metadata.get('question', '')}")
            examples.append(f"A: {doc.metadata.get('json_result', '')}")
        
        context = "\n".join(examples)
        
        # Prompt ngắn gọn hơn
        prompt = f"""Tạo JSON schema cho câu hỏi dựa theo ví dụ:

VÍ DỤ:
{context}

CÂU HỎI MỚI: {question}

QUAN TRỌNG: Trả về JSON với format chính xác:
{{
  "name": "Tên hệ thống",
  "desc": "Mô tả hệ thống",
  "tables": [
    {{
      "name": "tên_bảng",
      "cols": [
        {{"name": "id", "type": "ID", "pk": true}},
        {{"name": "tên_cột", "type": "STR"}},
        {{"name": "mô_tả", "type": "TXT", "null": true}},
        {{"name": "foreign_key_id", "type": "ID", "fk": {{"table": "target_table", "col": "id"}}}}
      ]
    }}
  ]
}}

CHỈ sử dụng các kiểu dữ liệu: ID, STR, TXT, TIME
Chỉ trả về JSON, không giải thích:"""
        
        try:
            print(f"🚀 Gửi prompt tới LLM...")
            response = self.llm.invoke(prompt)
            print(f"✅ LLM đã trả lời!")
            
            # Cố gắng parse và giải nén JSON từ response
            try:
                # Tìm JSON trong response (có thể có text khác xung quanh)
                json_start = response.find('{')
                json_end = response.rfind('}') + 1
                
                if json_start >= 0 and json_end > json_start:
                    json_str = response[json_start:json_end]
                    compressed_json = json.loads(json_str)
                    
                    # Debug: In ra JSON để xem cấu trúc
                    print(f"🔍 DEBUG - JSON từ LLM: {json.dumps(compressed_json, indent=2, ensure_ascii=False)}")
                    
                    # Chuẩn hóa format cho AI Compressor (đảm bảo có key 'desc')
                    if 'description' in compressed_json and 'desc' not in compressed_json:
                        compressed_json['desc'] = compressed_json['description']
                        print(f"🔄 Đã chuyển 'description' thành 'desc'")
                    elif 'desc' not in compressed_json:
                        compressed_json['desc'] = "Hệ thống được tạo tự động"
                        print(f"🔄 Đã thêm 'desc' mặc định")
                    
                    # Kiểm tra cấu trúc bắt buộc
                    required_keys = ['name', 'desc', 'tables']
                    missing_keys = [key for key in required_keys if key not in compressed_json]
                    if missing_keys:
                        print(f"❌ Thiếu keys: {missing_keys}")
                        return response
                    
                    print(f"🗜️ Giải nén JSON với AI Compressor...")
                    # Debug: In ra compressed_json cuối cùng
                    print(f"🔍 Compressed JSON cuối cùng: {json.dumps(compressed_json, indent=2, ensure_ascii=False)}")
                    
                    # Giải nén bằng AI Compressor với try-catch chi tiết
                    try:
                        decompressed_json = self.ai_compressor.decompress_from_ai(compressed_json)
                        print(f"✅ Giải nén thành công!")
                    except KeyError as e:
                        print(f"❌ Lỗi KeyError: {e}")
                        print(f"Keys có sẵn: {list(compressed_json.keys())}")
                        raise e
                    except Exception as e:
                        print(f"❌ Lỗi khác: {e}")
                        raise e
                    
                    # Trả về JSON đã giải nén
                    return json.dumps(decompressed_json, indent=2, ensure_ascii=False)
                else:
                    print(f"⚠️ Không tìm thấy JSON trong response, trả về raw response")
                    return response
                    
            except json.JSONDecodeError as e:
                print(f"⚠️ Lỗi parse JSON: {e}, trả về raw response")
                return response
            except Exception as e:
                print(f"⚠️ Lỗi giải nén: {e}, trả về raw response")
                return response
                
        except Exception as e:
            print(f"❌ Lỗi LLM: {e}")
            return f"Lỗi khi tạo schema: {str(e)}"
    
    def chat(self, question: str) -> Dict[str, Any]:
        """
        Chat với bot - chỉ sử dụng BLEU score để retrieval
        
        Args:
            question: Câu hỏi của người dùng
        """
        try:
            print(f"🔍 Tìm kiếm ví dụ tương tự bằng BLEU score")
            
            # Chỉ sử dụng BLEU score
            similar_docs = self.retrieve_with_bleu(question, k=2)
            
            print(f"🤖 Tạo schema với LLM...")
            # Dùng LLM để tạo response từ các ví dụ
            answer = self._generate_response_with_llm(question, similar_docs)
            
            response = {
                "answer": answer,
                "method": "bleu",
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
                "method": "bleu",
                "source_documents": []
            }

def main():
    """Demo BLEU RAG chatbot"""
    print("🎯 KHỞI TẠO DATABASE BLEU RAG CHATBOT")
    print("=" * 50)
    
    try:
        # Khởi tạo chatbot
        chatbot = DatabaseBLEURAGChatbot("database_training_data.csv")
        
        print("\n💬 DEMO BLEU RAG CHATBOT:")
        print("=" * 30)
        
        # Test question
        test_question = "Tạo database cho cửa hàng bán sách với 4 bảng: sách, tác giả, khách hàng, đơn hàng"
        
        print(f"\n🔹 Câu hỏi test: {test_question}")
        print("-" * 40)
        
        # Test với BLEU
        result = chatbot.chat(test_question)
        
        print(f"\n📊 KẾT QUẢ BLEU RAG:")
        print("=" * 50)
        print(f" Kết quả: {result['answer'][:300]}...")
        print(f"📚 Số tài liệu tham khảo: {len(result['source_documents'])}")
        if result['source_documents']:
            for i, doc in enumerate(result['source_documents']):
                question_ref = doc['metadata'].get('question', 'N/A')[:50]
                print(f"   - Tài liệu {i+1}: {question_ref}...")
        
        # Interactive mode
        print(f"\n🎮 CHẾ ĐỘ INTERACTIVE:")
        print("Nhập câu hỏi (hoặc 'exit' để thoát):")
        
        while True:
            user_input = input("\n💭 Bạn: ")
            if user_input.lower() in ['exit', 'quit', 'thoát']:
                break
            
            question = user_input.strip()
            response = chatbot.chat(question)
            print(f"🤖 Bot (BLEU): {response['answer']}")
            
            if response['source_documents']:
                print(f"📚 (Tham khảo từ {len(response['source_documents'])} ví dụ)")
    
    except Exception as e:
        print(f"❌ Lỗi: {str(e)}")
        print("\n🔧 Hướng dẫn khắc phục:")
        print("1. Cài đặt dependencies: pip install langchain langchain-community nltk ollama")
        print("2. Cài đặt Ollama và pull model: ollama pull mistral")
        print("3. Đảm bảo file database_training_data.csv tồn tại")

if __name__ == "__main__":
    main()
