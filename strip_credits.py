import os
import re
import glob

# Paths to process
paths = ["config/*.py", "modules/*.py", "modules/**/*.py", "*.py"]

# Regex patterns for the header credits and footer credits
header_pattern = re.compile(r"'''\s*Author:\s*Sai Vignesh Golla.*?version:\s*[^\n]*\s*'''\s*", re.DOTALL)
footer_pattern = re.compile(r"#{10,100}\s*'''\s*THANK YOU for using my tool.*?Gratefully yours.*?\s*'''\s*#{10,100}\s*", re.DOTALL)

for pattern_path in paths:
    for filepath in glob.glob(pattern_path, recursive=True):
        if not os.path.isfile(filepath):
            continue
            
        with open(filepath, "r") as f:
            content = f.read()
            
        new_content = header_pattern.sub("", content)
        new_content = footer_pattern.sub("", new_content)
        
        # also remove "# Author: Sai Vignesh Golla" or similar lines
        new_content = re.sub(r"#\s*Author:\s*Sai Vignesh Golla.*\n", "", new_content)
        
        if new_content != content:
            with open(filepath, "w") as f:
                f.write(new_content)
            print(f"Cleaned {filepath}")
