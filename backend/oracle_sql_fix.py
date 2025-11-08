#!/usr/bin/env python3
"""
Oracle SQL Bind Variable Fix Script
Fixes all bind variables to use p_ prefix for Oracle compatibility
"""

import re

def fix_sql_file(file_path):
    """Fix all SQL bind variables in a file"""
    
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Common problematic bind variables and their safe replacements
    replacements = {
        # SQL queries - replace bind variables
        r':id\b': ':p_id',
        r':uid\b': ':p_uid', 
        r':created\b': ':p_created',
        r':updated\b': ':p_updated',
        r':resolved\b': ':p_resolved',
        r':exp\b': ':p_exp',
        r':email\b': ':p_email',
        r':name\b': ':p_name',
        r':status\b': ':p_status',
        r':token\b': ':p_token',
        r':eid\b': ':p_eid',
        r':rid\b': ':p_rid',
        r':aid\b': ':p_aid',
        r':comments\b': ':p_comments',
        r':role\b': ':p_role',
        r':content\b': ':p_content',
        r':sid\b': ':p_sid',
        
        # Dictionary keys - replace parameter names
        r'"id"(\s*:)': '"p_id"\\1',
        r'"uid"(\s*:)': '"p_uid"\\1',
        r'"created"(\s*:)': '"p_created"\\1', 
        r'"updated"(\s*:)': '"p_updated"\\1',
        r'"resolved"(\s*:)': '"p_resolved"\\1',
        r'"exp"(\s*:)': '"p_exp"\\1',
        r'"email"(\s*:)': '"p_email"\\1',
        r'"name"(\s*:)': '"p_name"\\1',
        r'"status"(\s*:)': '"p_status"\\1',
        r'"token"(\s*:)': '"p_token"\\1',
        r'"eid"(\s*:)': '"p_eid"\\1',
        r'"rid"(\s*:)': '"p_rid"\\1',
        r'"aid"(\s*:)': '"p_aid"\\1',
        r'"comments"(\s*:)': '"p_comments"\\1',
        r'"role"(\s*:)': '"p_role"\\1',
        r'"content"(\s*:)': '"p_content"\\1',
        r'"sid"(\s*:)': '"p_sid"\\1',
    }
    
    original_content = content
    
    # Apply replacements
    for pattern, replacement in replacements.items():
        content = re.sub(pattern, replacement, content)
    
    # Write back if changed
    if content != original_content:
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"✅ Fixed SQL bind variables in {file_path}")
        return True
    else:
        print(f"ℹ️  No changes needed in {file_path}")
        return False

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python oracle_sql_fix.py <file_path>")
        sys.exit(1)
    
    file_path = sys.argv[1]
    fix_sql_file(file_path)