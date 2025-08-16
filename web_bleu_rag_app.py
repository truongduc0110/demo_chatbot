from flask import Flask, render_template, request, jsonify
import json
import sys
import os

# Import các module cần thiết
try:
    from bleu_rag_chatbot import DatabaseBLEURAGChatbot
    from ai_compressor import AIPromptCompressor
    print("✅ Import thành công!")
except ImportError as e:
    print(f"❌ Lỗi import: {e}")
    sys.exit(1)

app = Flask(__name__)

# Khởi tạo chatbot globally
chatbot = None

def init_chatbot():
    """Khởi tạo chatbot một lần duy nhất"""
    global chatbot
    if chatbot is None:
        try:
            print("🚀 Đang khởi tạo BLEU RAG Chatbot...")
            chatbot = DatabaseBLEURAGChatbot("data_demo/database_training_data.csv")
            print("✅ Chatbot đã sẵn sàng!")
        except Exception as e:
            print(f"❌ Lỗi khởi tạo chatbot: {e}")
            return False
    return True

@app.route('/')
def index():
    """Trang chủ"""
    return render_template('bleu_rag_index.html')

@app.route('/chat', methods=['POST'])
def chat():
    """API endpoint cho chat"""
    try:
        # Kiểm tra chatbot đã được khởi tạo chưa
        if not init_chatbot():
            return jsonify({
                'error': 'Không thể khởi tạo chatbot',
                'compressed_answer': '',
                'decompressed_answer': '',
                'bleu_scores': [],
                'source_documents': []
            }), 500
        
        # Lấy câu hỏi từ request
        data = request.get_json()
        question = data.get('question', '').strip()
        
        if not question:
            return jsonify({
                'error': 'Vui lòng nhập câu hỏi',
                'compressed_answer': '',
                'decompressed_answer': '',
                'bleu_scores': [],
                'source_documents': []
            }), 400
        
        print(f"🔍 Đang xử lý câu hỏi: {question}")
        
        # Gọi chatbot để lấy response
        response = chatbot.chat(question)
        
        if 'error' in response or not response.get('answer'):
            return jsonify({
                'error': response.get('answer', 'Lỗi không xác định'),
                'compressed_answer': '',
                'decompressed_answer': '',
                'bleu_scores': [],
                'source_documents': response.get('source_documents', [])
            }), 500
        
        raw_answer = response['answer']
        
        # Thử extract JSON từ câu trả lời
        try:
            # Tìm JSON trong câu trả lời
            start_idx = raw_answer.find('{')
            end_idx = raw_answer.rfind('}')
            
            if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                json_str = raw_answer[start_idx:end_idx+1]
                
                # Validate JSON
                json_data = json.loads(json_str)
                
                # Compress JSON (giả lập - thực tế có thể cần compress thực sự)
                compressed_answer = json_str
                
                # Decompress JSON sử dụng ai_compressor
                try:
                    # Khởi tạo compressor
                    compressor = AIPromptCompressor()
                    
                    # Giải nén từ dạng AI compressed
                    decompressed_answer = compressor.decompress_from_ai(json_data)
                    
                    # Format lại JSON đẹp
                    formatted_json = json.dumps(decompressed_answer, ensure_ascii=False, indent=2)
                    
                except Exception as decompress_error:
                    print(f"⚠️ Lỗi giải nén: {decompress_error}")
                    # Nếu không giải nén được, sử dụng JSON gốc
                    formatted_json = json.dumps(json_data, ensure_ascii=False, indent=2)
                    decompressed_answer = json_data
            else:
                # Không tìm thấy JSON hợp lệ
                compressed_answer = raw_answer
                formatted_json = raw_answer
                decompressed_answer = raw_answer
                
        except json.JSONDecodeError as e:
            print(f"⚠️ Lỗi parse JSON: {e}")
            compressed_answer = raw_answer
            formatted_json = raw_answer
            decompressed_answer = raw_answer
        
        # Lấy BLEU scores từ source documents
        bleu_scores = []
        if response.get('source_documents'):
            for i, doc in enumerate(response['source_documents']):
                doc_question = doc['metadata'].get('question', 'N/A')
                # Tính BLEU score giữa query và document question
                try:
                    bleu_score = chatbot.bleu_scorer.calculate_bleu_score(question, doc_question)
                    bleu_scores.append({
                        'document_index': i + 1,
                        'document_question': doc_question[:100] + "..." if len(doc_question) > 100 else doc_question,
                        'bleu_score': round(bleu_score, 4)
                    })
                except:
                    bleu_scores.append({
                        'document_index': i + 1,
                        'document_question': doc_question[:100] + "..." if len(doc_question) > 100 else doc_question,
                        'bleu_score': 0.0
                    })
        
        return jsonify({
            'success': True,
            'compressed_answer': compressed_answer,
            'decompressed_answer': formatted_json,
            'bleu_scores': bleu_scores,
            'source_documents': response.get('source_documents', []),
            'method': 'BLEU Score Retrieval'
        })
        
    except Exception as e:
        print(f"❌ Lỗi server: {e}")
        return jsonify({
            'error': f'Lỗi server: {str(e)}',
            'compressed_answer': '',
            'decompressed_answer': '',
            'bleu_scores': [],
            'source_documents': []
        }), 500

@app.route('/health')
def health():
    """Health check endpoint"""
    try:
        if init_chatbot():
            return jsonify({
                'status': 'healthy',
                'chatbot': 'ready',
                'message': 'BLEU RAG Chatbot đang hoạt động'
            })
        else:
            return jsonify({
                'status': 'unhealthy',
                'chatbot': 'not_ready',
                'message': 'Chatbot chưa sẵn sàng'
            }), 500
    except Exception as e:
        return jsonify({
            'status': 'error',
            'message': str(e)
        }), 500

if __name__ == '__main__':
    print("🌐 BLEU RAG Web App")
    print("=" * 30)
    
    # Kiểm tra dependencies
    try:
        print("🔍 Kiểm tra file cần thiết...")
        if not os.path.exists("data_demo/database_training_data.csv"):
            print("❌ Không tìm thấy file database_training_data.csv")
            sys.exit(1)
        
        if not os.path.exists("templates"):
            print("📁 Tạo thư mục templates...")
            os.makedirs("templates")
        
        print("✅ Tất cả file cần thiết đã có!")
        
        # Khởi tạo chatbot trước khi start server
        print("🚀 Đang khởi tạo chatbot...")
        if init_chatbot():
            print("🌟 Chatbot đã sẵn sàng!")
            print("🌐 Starting Flask server...")
            print("📍 Truy cập: http://localhost:5000")
            app.run(debug=True, host='0.0.0.0', port=5000)
        else:
            print("❌ Không thể khởi tạo chatbot")
            sys.exit(1)
            
    except KeyboardInterrupt:
        print("\n👋 Đang thoát...")
    except Exception as e:
        print(f"❌ Lỗi: {e}")
        print("\n🔧 Hướng dẫn khắc phục:")
        print("1. Cài đặt: pip install flask langchain langchain-community nltk")
        print("2. Cài đặt Ollama và pull model: ollama pull mistral")
        print("3. Đảm bảo file database_training_data.csv tồn tại")
