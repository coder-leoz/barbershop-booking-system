"""生成 bcrypt 密码哈希的辅助脚本

用法（需先安装依赖）：
    python scripts/hash_password.py 123456

用途：为 sql/init.sql 中的种子用户生成真实的 password_hash。
init.sql 里的哈希是占位符，本地开发时请用本脚本生成后替换。
"""
import sys
from pathlib import Path

# 允许从 backend 目录直接运行：把项目根加入 import 路径
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.core.security import hash_password  # noqa: E402

if __name__ == "__main__":
    plain = sys.argv[1] if len(sys.argv) > 1 else "123456"
    print(f"明文: {plain}")
    print(f"哈希: {hash_password(plain)}")
