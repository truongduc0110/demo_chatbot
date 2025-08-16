import json
import copy

class AIPromptCompressor:
    """Nén JSON database schema để tối ưu cho AI prompt - chỉ giữ thông tin cốt lõi"""
    
    def __init__(self):
        # Mapping datatype ngắn gọn
        self.datatype_map = {
            "BIGINT(20)": "ID",
            "VARCHAR(255)": "STR", 
            "TEXT": "TXT",
            "TIMESTAMP": "TIME"
        }
        
        # Reverse mapping để decode
        self.reverse_datatype_map = {v: k for k, v in self.datatype_map.items()}
        
        # Các thuộc tính có thể bỏ qua cho AI
        self.ignore_attrs = [
            "precisionValue", "scaleValue", "isUnique", "isAutoIncrement", 
            "defaultValue", "comment", "backgroundColor", "borderColor",
            "borderWidth", "borderStyle", "borderRadius", "rotation", 
            "zindex", "width", "height", "strokeColor", "strokeWidth",
            "strokeStyle", "isAnimated", "sourceArrowType", "targetArrowType",
            "onUpdate", "onDelete", "isEnforced"
        ]
    
    def compress_for_ai(self, json_data):
        """Nén JSON chỉ giữ thông tin cốt lõi cho AI"""
        compressed = {
            "name": json_data["name"],
            "desc": json_data["description"],
            "tables": []
        }
        
        for model in json_data["models"]:
            table = {
                "name": model["name"],
                "cols": []
            }
            
            for attr in model["attributes"]:
                col = {
                    "name": attr["name"],
                    "type": self._compress_datatype(attr["dataType"], attr.get("length"))
                }
                
                # Chỉ thêm các thuộc tính quan trọng
                if attr.get("isNullable", False):
                    col["null"] = True
                    
                if attr.get("isPrimaryKey", False):
                    col["pk"] = True
                    
                if attr.get("isForeignKey", False):
                    connection = attr.get("connection")
                    if connection:
                        col["fk"] = {
                            "table": connection["targetModelName"],
                            "col": connection["targetAttributeName"]
                        }
                
                table["cols"].append(col)
            
            compressed["tables"].append(table)
        
        return compressed
    
    def _compress_datatype(self, datatype, length):
        """Nén datatype thành dạng ngắn gọn"""
        # Kiểm tra mapping trực tiếp
        if datatype in self.datatype_map:
            return self.datatype_map[datatype]
        
        # Xử lý VARCHAR với length khác 255
        if datatype.startswith("VARCHAR") and length and length != 255:
            return f"STR{length}"
        
        # Xử lý BIGINT với length khác 20  
        if datatype.startswith("BIGINT") and length and length != 20:
            return f"ID{length}"
            
        return datatype
    
    def decompress_from_ai(self, compressed_data):
        """Giải nén từ dạng AI về JSON đầy đủ"""
        # Template mặc định đầy đủ
        decompressed = {
            "id": 1,
            "name": compressed_data["name"],
            "description": compressed_data["desc"],
            "databaseType": "MYSQL",
            "version": "8.0",
            "charset": "utf8mb4",
            "collation": "utf8mb4_unicode_ci",
            "isPublic": False,
            "isTemplate": True,
            "zoomLevel": 1.0,
            "panX": 0.0,
            "panY": 0.0,
            "models": []
        }
        
        for i, table in enumerate(compressed_data["tables"]):
            model = {
                "id": i + 1,
                "nodeId": f"model_{table['name'].lower()}",
                "name": table["name"],
                "modelType": "TABLE",
                "positionX": 100.0 + (i * 400),
                "positionY": 100.0 + (i * 200),
                "width": 200.0,
                "height": 120.0,
                "backgroundColor": "#f1f5f9",
                "borderColor": "#e2e8f0",
                "borderWidth": 2,
                "borderStyle": None,
                "borderRadius": 8,
                "rotation": None,
                "attributes": [],
                "zindex": 1
            }
            
            for j, col in enumerate(table["cols"]):
                attr = {
                    "id": (i + 1) * 10 + j + 1,
                    "name": col["name"],
                    "attributeOrder": j
                }
                
                # Giải nén datatype
                datatype_info = self._decompress_datatype(col["type"])
                attr.update(datatype_info)
                
                # Giải nén thuộc tính
                attr["isNullable"] = col.get("null", False)
                attr["isPrimaryKey"] = col.get("pk", False)
                attr["isForeignKey"] = "fk" in col
                attr["isUnique"] = None
                attr["isAutoIncrement"] = None
                attr["defaultValue"] = None
                attr["comment"] = None
                attr["precisionValue"] = None
                attr["scaleValue"] = None
                
                # Xử lý index
                if col.get("pk"):
                    attr["hasIndex"] = True
                    attr["indexName"] = "PRIMARY"
                    attr["indexType"] = "PRIMARY"
                elif "fk" in col:
                    attr["hasIndex"] = True
                    attr["indexName"] = f"idx_{table['name'].lower()}_{col['name']}"
                    attr["indexType"] = "INDEX"
                else:
                    attr["hasIndex"] = None
                    attr["indexName"] = None
                    attr["indexType"] = None
                
                # Xử lý foreign key
                if "fk" in col:
                    fk_info = col["fk"]
                    attr["connection"] = {
                        "id": len([c for c in table["cols"][:j+1] if "fk" in c]),
                        "connectionType": "MANY_TO_ONE",
                        "targetModelName": fk_info["table"],
                        "targetAttributeName": fk_info["col"],
                        "foreignKeyName": f"fk_{table['name'].lower()}_{col['name']}",
                        "onUpdate": None,
                        "onDelete": None,
                        "isEnforced": None,
                        "strokeColor": "#4A90E2",
                        "strokeWidth": 2,
                        "strokeStyle": None,
                        "isAnimated": True,
                        "sourceArrowType": None,
                        "targetArrowType": "CROW_FOOT"
                    }
                else:
                    attr["connection"] = None
                
                model["attributes"].append(attr)
            
            decompressed["models"].append(model)
        
        return decompressed
    
    def _decompress_datatype(self, compressed_type):
        """Giải nén datatype từ dạng ngắn"""
        if compressed_type == "ID":
            return {"dataType": "BIGINT(20)", "length": 20}
        elif compressed_type == "STR":
            return {"dataType": "VARCHAR(255)", "length": 255}
        elif compressed_type == "TXT":
            return {"dataType": "TEXT", "length": None}
        elif compressed_type == "TIME":
            return {"dataType": "TIMESTAMP", "length": None}
        elif compressed_type == "INT":  # Thêm mapping cho INT
            return {"dataType": "INT", "length": None}
        elif compressed_type.startswith("STR"):
            length = int(compressed_type[3:])
            return {"dataType": f"VARCHAR({length})", "length": length}
        elif compressed_type.startswith("ID"):
            length = int(compressed_type[2:])
            return {"dataType": f"BIGINT({length})", "length": length}
        else:
            return {"dataType": compressed_type, "length": None}

def demo_decompress_compressed_file():
    """Demo giải nén file đã nén sẵn"""
    compressor = AIPromptCompressor()
    
    # Đọc file đã nén
    try:
        with open('db2_danen.json', 'r', encoding='utf-8') as f:
            compressed_data = json.load(f)
        
        print("🗜️ FILE ĐÃ NÉN:")
        print("=" * 60)
        print(json.dumps(compressed_data, indent=2, ensure_ascii=False))
        
        # Giải nén ra file đầy đủ
        decompressed = compressor.decompress_from_ai(compressed_data)
        
        # Lưu file giải nén
        with open('db2_decompressed_full.json', 'w', encoding='utf-8') as f:
            json.dump(decompressed, f, indent=2, ensure_ascii=False)
        
        print(f"\n✅ ĐÃ GIẢI NÉN THÀNH CÔNG!")
        print(f"📄 File gốc nén: db2_đã nén.json")
        print(f"📄 File đã giải nén: db2_decompressed_full.json")
        
        # Thống kê
        compressed_size = len(json.dumps(compressed_data))
        decompressed_size = len(json.dumps(decompressed))
        
        print(f"\n📊 THỐNG KÊ GIẢI NÉN:")
        print(f"🗜️ File nén: {compressed_size:,} ký tự")
        print(f"📋 File đầy đủ: {decompressed_size:,} ký tự")
        print(f"📈 Tỷ lệ giải nén: {(decompressed_size / compressed_size):.1f}x")
        
        print(f"\n🔍 THÔNG TIN HỆ THỐNG:")
        print(f"• Tên: {compressed_data['name']}")
        print(f"• Mô tả: {compressed_data['desc']}")
        print(f"• Số bảng: {len(compressed_data['tables'])}")
        
        for table in compressed_data['tables']:
            print(f"  📋 {table['name']}: {len(table['cols'])} cột")
        
        return True
        
    except FileNotFoundError:
        print("❌ Không tìm thấy file 'db2_đã nén.json'")
        return False
    except Exception as e:
        print(f"❌ Lỗi giải nén: {e}")
        return False

def demo_ai_compression():
    """Demo compression cho AI prompt"""
    compressor = AIPromptCompressor()
    
    # Đọc file gốc
    with open('db.json', 'r', encoding='utf-8') as f:
        original_data = json.load(f)
    
    # Nén cho AI
    ai_compressed = compressor.compress_for_ai(original_data)
    
    print("🤖 JSON ĐƯỢC TỐI ƯU CHO AI PROMPT:")
    print("=" * 60)
    print(json.dumps(ai_compressed, indent=2, ensure_ascii=False))
    
    # Lưu file nén cho AI
    with open('db_ai_compressed.json', 'w', encoding='utf-8') as f:
        json.dump(ai_compressed, f, indent=2, ensure_ascii=False)
    
    # Giải nén lại
    decompressed = compressor.decompress_from_ai(ai_compressed)
    
    # Lưu file giải nén
    with open('db_ai_decompressed.json', 'w', encoding='utf-8') as f:
        json.dump(decompressed, f, indent=2, ensure_ascii=False)
    
    # So sánh kích thước
    original_size = len(json.dumps(original_data))
    ai_size = len(json.dumps(ai_compressed))
    decompressed_size = len(json.dumps(decompressed))
    
    print(f"\n📊 THỐNG KÊ:")
    print(f"📦 Dữ liệu gốc: {original_size:,} ký tự")
    print(f"🤖 Nén cho AI: {ai_size:,} ký tự")
    print(f"🔄 Giải nén lại: {decompressed_size:,} ký tự")
    print(f"🎯 Tiết kiệm cho AI: {((original_size - ai_size) / original_size * 100):.1f}%")
    
    print(f"\n✅ THÔNG TIN GIỮ LẠI CHO AI:")
    print("• Tên database và mô tả")
    print("• Tên bảng và cột")
    print("• Kiểu dữ liệu (ID, STR, TXT, TIME)")
    print("• Primary key (pk)")
    print("• Foreign key (fk)")
    print("• Nullable (null)")
    
    print(f"\n❌ THÔNG TIN BỊ LOẠI BỎ:")
    print("• Tất cả thuộc tính UI/giao diện")
    print("• ID số của các phần tử")
    print("• Thông tin vị trí, màu sắc")
    print("• Metadata database (charset, version...)")
    print("• Chi tiết index và connection styling")

if __name__ == "__main__":
    print("🚀 AI COMPRESSOR DEMO")
    print("=" * 60)
    
    # Menu lựa chọn
    print("\n📋 CHỌN DEMO:")
    print("1. Demo nén file gốc (db2.json)")
    print("2. Demo giải nén file đã nén (db2_đã nén.json)")
    print("3. Chạy cả hai")
    
    choice = input("\nNhập lựa chọn (1/2/3): ").strip()
    
    if choice == "1":
        print("\n🔄 Chạy demo nén file gốc...")
        demo_ai_compression()
    elif choice == "2":
        print("\n🔄 Chạy demo giải nén file đã nén...")
        demo_decompress_compressed_file()
    elif choice == "3":
        print("\n🔄 Chạy demo nén file gốc...")
        demo_ai_compression()
        print("\n" + "="*60)
        print("\n🔄 Chạy demo giải nén file đã nén...")
        demo_decompress_compressed_file()
    else:
        print("❌ Lựa chọn không hợp lệ!")
