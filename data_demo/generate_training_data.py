import csv
import json
import random

class DatabaseSchemaGenerator:
    """Tạo dữ liệu training cho chatbot RAG tạo database schema"""
    
    def __init__(self):
        # Các domain phổ biến
        self.domains = [
            "E-commerce", "Blog", "Social Media", "Learning Management", "Task Management",
            "Hotel Booking", "Restaurant", "Library", "Hospital", "School",
            "Banking", "Real Estate", "Inventory", "CRM", "HR Management",
            "Event Management", "Music Streaming", "Video Sharing", "News Portal", "Forum"
        ]
        
        # Các bảng phổ biến theo domain
        self.domain_tables = {
            "E-commerce": ["User", "Product", "Category", "Order", "OrderItem", "Cart", "Review", "Payment"],
            "Blog": ["User", "Post", "Comment", "Category", "Tag", "Media"],
            "Social Media": ["User", "Post", "Comment", "Like", "Follow", "Message", "Group"],
            "Learning Management": ["User", "Course", "Lesson", "Assignment", "Grade", "Enrollment"],
            "Task Management": ["User", "Project", "Task", "Comment", "Attachment", "Team"],
            "Hotel Booking": ["User", "Hotel", "Room", "Booking", "Payment", "Review"],
            "Restaurant": ["User", "Menu", "Order", "OrderItem", "Table", "Reservation"],
            "Library": ["User", "Book", "Author", "Category", "Borrowing", "Fine"],
            "Hospital": ["Patient", "Doctor", "Appointment", "Treatment", "Medicine", "Room"],
            "School": ["Student", "Teacher", "Class", "Subject", "Grade", "Attendance"],
            "Banking": ["Customer", "Account", "Transaction", "Loan", "Card", "Branch"],
            "Real Estate": ["User", "Property", "Agent", "Viewing", "Offer", "Contract"],
            "Inventory": ["Product", "Category", "Supplier", "Stock", "Order", "Warehouse"],
            "CRM": ["Customer", "Lead", "Deal", "Contact", "Activity", "Campaign"],
            "HR Management": ["Employee", "Department", "Position", "Salary", "Attendance", "Leave"],
            "Event Management": ["Event", "User", "Ticket", "Venue", "Speaker", "Registration"],
            "Music Streaming": ["User", "Song", "Album", "Artist", "Playlist", "Genre"],
            "Video Sharing": ["User", "Video", "Comment", "Like", "Subscribe", "Channel"],
            "News Portal": ["User", "Article", "Category", "Comment", "Author", "Tag"],
            "Forum": ["User", "Topic", "Post", "Comment", "Category", "Vote"]
        }
        
        # Các cột phổ biến theo bảng
        self.table_columns = {
            "User": ["id:ID:pk", "username:STR", "email:STR", "password:STR", "full_name:STR:null", "phone:STR:null", "avatar:STR:null", "created_at:TIME", "updated_at:TIME"],
            "Customer": ["id:ID:pk", "name:STR", "email:STR", "phone:STR", "address:STR:null", "created_at:TIME", "updated_at:TIME"],
            "Product": ["id:ID:pk", "name:STR", "description:TXT:null", "price:STR", "stock:ID", "category_id:ID:fk:Category", "created_at:TIME", "updated_at:TIME"],
            "Post": ["id:ID:pk", "title:STR", "content:TXT:null", "user_id:ID:fk:User", "status:STR", "published_at:TIME:null", "created_at:TIME", "updated_at:TIME"],
            "Comment": ["id:ID:pk", "content:TXT", "user_id:ID:fk:User", "parent_id:ID:null:fk:Comment", "created_at:TIME", "updated_at:TIME"],
            "Order": ["id:ID:pk", "user_id:ID:fk:User", "total_amount:STR", "status:STR", "order_date:TIME", "created_at:TIME", "updated_at:TIME"],
            "Category": ["id:ID:pk", "name:STR", "description:TXT:null", "parent_id:ID:null:fk:Category", "created_at:TIME", "updated_at:TIME"],
            "Payment": ["id:ID:pk", "order_id:ID:fk:Order", "amount:STR", "method:STR", "status:STR", "created_at:TIME"],
            "Review": ["id:ID:pk", "user_id:ID:fk:User", "rating:ID", "comment:TXT:null", "created_at:TIME"],
            "Tag": ["id:ID:pk", "name:STR", "description:TXT:null", "created_at:TIME"],
            "Media": ["id:ID:pk", "filename:STR", "path:STR", "type:STR", "size:ID", "created_at:TIME"],
            "Course": ["id:ID:pk", "title:STR", "description:TXT:null", "instructor_id:ID:fk:User", "price:STR", "created_at:TIME", "updated_at:TIME"],
            "Task": ["id:ID:pk", "title:STR", "description:TXT:null", "project_id:ID:fk:Project", "assignee_id:ID:fk:User", "status:STR", "due_date:TIME:null", "created_at:TIME", "updated_at:TIME"],
            "Project": ["id:ID:pk", "name:STR", "description:TXT:null", "owner_id:ID:fk:User", "status:STR", "start_date:TIME", "end_date:TIME:null", "created_at:TIME", "updated_at:TIME"]
        }
    
    def generate_question_variations(self):
        """Tạo các biến thể câu hỏi"""
        questions = []
        
        # Các template câu hỏi
        templates = [
            "Tạo database {} có {} bảng: {}",
            "Thiết kế cơ sở dữ liệu {} với {} bảng: {}",
            "Xây dựng schema database {} gồm {} bảng: {}",
            "Tạo cấu trúc database cho {} với {} bảng: {}",
            "Thiết kế database {} bao gồm {} bảng: {}",
            "Xây dựng database {} có {} bảng chính: {}",
            "Tạo schema cho hệ thống {} với {} bảng: {}",
            "Thiết kế cơ sở dữ liệu cho {} gồm {} bảng: {}",
            "Xây dựng database {} với cấu trúc {} bảng: {}",
            "Tạo database cho {} có {} bảng: {}"
        ]
        
        # Tạo 100 câu hỏi
        for i in range(100):
            # Chọn domain ngẫu nhiên
            domain = random.choice(self.domains)
            domain_name = domain.lower().replace(" ", " ")
            
            # Chọn số lượng bảng (3-8 bảng)
            num_tables = random.randint(3, 8)
            tables = random.sample(self.domain_tables[domain], min(num_tables, len(self.domain_tables[domain])))
            
            # Tạo câu hỏi
            template = random.choice(templates)
            table_list = ", ".join(tables)
            question = template.format(domain_name, num_tables, table_list)
            
            # Tạo JSON schema
            schema = self.generate_schema(domain, tables)
            
            questions.append({
                "question": question,
                "schema": schema
            })
        
        return questions
    
    def generate_schema(self, domain, tables):
        """Tạo JSON schema theo format yêu cầu"""
        schema = {
            "name": f"{domain} System",
            "desc": f"{domain} database schema",
            "tables": []
        }
        
        for table_name in tables:
            table = {
                "name": table_name,
                "cols": []
            }
            
            # Lấy cột mặc định hoặc tạo cột cơ bản
            if table_name in self.table_columns:
                cols_def = self.table_columns[table_name]
            else:
                # Tạo cột cơ bản
                cols_def = [
                    "id:ID:pk",
                    "name:STR",
                    "description:TXT:null",
                    "created_at:TIME",
                    "updated_at:TIME"
                ]
            
            for col_def in cols_def:
                col = self.parse_column_definition(col_def, tables)
                if col:
                    table["cols"].append(col)
            
            schema["tables"].append(table)
        
        return schema
    
    def parse_column_definition(self, col_def, available_tables):
        """Parse định nghĩa cột từ string"""
        parts = col_def.split(":")
        col_name = parts[0]
        col_type = parts[1]
        
        col = {
            "name": col_name,
            "type": col_type
        }
        
        # Xử lý các thuộc tính
        for i in range(2, len(parts)):
            attr = parts[i]
            if attr == "pk":
                col["pk"] = True
            elif attr == "null":
                col["null"] = True
            elif attr == "fk":
                # Foreign key - lấy bảng từ parts tiếp theo
                if i + 1 < len(parts):
                    target_table = parts[i + 1]
                    if target_table in available_tables:
                        col["fk"] = {
                            "table": target_table,
                            "col": "id"
                        }
        
        return col
    
    def save_to_csv(self, questions, filename="database_training_data.csv"):
        """Lưu dữ liệu vào file CSV"""
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.writer(csvfile)
            
            # Header
            writer.writerow(["question", "result"])
            
            # Data
            for item in questions:
                question = item["question"]
                result = json.dumps(item["schema"], ensure_ascii=False)
                writer.writerow([question, result])
        
        print(f"✅ Đã tạo file {filename} với {len(questions)} bản ghi")

def main():
    generator = DatabaseSchemaGenerator()
    
    print("🚀 Đang tạo 100 bản ghi training data...")
    questions = generator.generate_question_variations()
    
    # Lưu vào CSV
    generator.save_to_csv(questions)
    
    # Hiển thị một vài ví dụ
    print("\n📋 VÍ DỤ 5 BẢN GHI ĐẦU TIÊN:")
    print("=" * 80)
    
    for i in range(5):
        print(f"\n🔹 Bản ghi {i+1}:")
        print(f"Câu hỏi: {questions[i]['question']}")
        print(f"Kết quả: {json.dumps(questions[i]['schema'], ensure_ascii=False, indent=2)[:200]}...")
        print("-" * 40)
    
    print(f"\n✅ Hoàn thành! File 'database_training_data.csv' đã được tạo với 100 bản ghi.")
    print("📊 Dữ liệu này có thể được sử dụng để training chatbot RAG.")

if __name__ == "__main__":
    main()
