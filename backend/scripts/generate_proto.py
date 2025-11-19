"""
生成 gRPC Python 代码的脚本
"""
import subprocess
import os
from pathlib import Path

def generate_proto():
    """生成 proto 文件对应的 Python 代码"""
    proto_dir = Path(__file__).parent.parent / "proto"
    output_dir = Path(__file__).parent.parent / "app" / "grpc_services" / "generated"
    
    # 创建输出目录
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 查找所有 proto 文件
    proto_files = list(proto_dir.glob("*.proto"))
    
    for proto_file in proto_files:
        cmd = [
            "python", "-m", "grpc_tools.protoc",
            f"--proto_path={proto_dir}",
            f"--python_out={output_dir}",
            f"--grpc_python_out={output_dir}",
            str(proto_file)
        ]
        
        print(f"生成 {proto_file.name}...")
        subprocess.run(cmd, check=True)
    
    print("所有 proto 文件已生成完成！")

if __name__ == "__main__":
    generate_proto()

