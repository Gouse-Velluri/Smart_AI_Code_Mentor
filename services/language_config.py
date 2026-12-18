"""Central registry for 10 supported programming languages."""

LANGUAGES = {
    "python": {
        "id": "python",
        "name": "Python 3",
        "filename": "main.py",
        "cm_mode": "python",
        "starter": "# Read input from stdin and print the required output\n",
    },
    "javascript": {
        "id": "javascript",
        "name": "JavaScript (Node.js)",
        "filename": "main.js",
        "cm_mode": "javascript",
        "starter": "const fs = require('fs');\nconst input = fs.readFileSync(0, 'utf-8').trim();\n// Write your solution\n",
    },
    "c": {
        "id": "c",
        "name": "C (GCC)",
        "filename": "main.c",
        "cm_mode": "text/x-csrc",
        "starter": "#include <stdio.h>\n\nint main() {\n    // Write your solution\n    return 0;\n}\n",
    },
    "cpp": {
        "id": "cpp",
        "name": "C++ (G++)",
        "filename": "main.cpp",
        "cm_mode": "text/x-c++src",
        "starter": "#include <iostream>\nusing namespace std;\n\nint main() {\n    // Write your solution\n    return 0;\n}\n",
    },
    "java": {
        "id": "java",
        "name": "Java",
        "filename": "Main.java",
        "cm_mode": "text/x-java",
        "starter": "import java.util.*;\n\npublic class Main {\n    public static void main(String[] args) {\n        Scanner sc = new Scanner(System.in);\n        // Write your solution\n    }\n}\n",
    },
    "csharp": {
        "id": "csharp",
        "name": "C# (.NET)",
        "filename": "Program.cs",
        "cm_mode": "text/x-csharp",
        "starter": "using System;\n\nclass Program {\n    static void Main() {\n        // Write your solution\n    }\n}\n",
    },
    "go": {
        "id": "go",
        "name": "Go",
        "filename": "main.go",
        "cm_mode": "go",
        "starter": "package main\n\nimport \"fmt\"\n\nfunc main() {\n    // Write your solution\n    _ = fmt.Println\n}\n",
    },
    "rust": {
        "id": "rust",
        "name": "Rust",
        "filename": "main.rs",
        "cm_mode": "rust",
        "starter": "use std::io::{self, Read};\n\nfn main() {\n    let mut input = String::new();\n    io::stdin().read_to_string(&mut input).unwrap();\n    // Write your solution\n}\n",
    },
    "php": {
        "id": "php",
        "name": "PHP",
        "filename": "main.php",
        "cm_mode": "php",
        "starter": "<?php\n$input = trim(stream_get_contents(STDIN));\n// Write your solution\n",
    },
    "ruby": {
        "id": "ruby",
        "name": "Ruby",
        "filename": "main.rb",
        "cm_mode": "ruby",
        "starter": "input = STDIN.read.strip\n# Write your solution\n",
    },
}

SUPPORTED_LANGUAGE_IDS = set(LANGUAGES.keys())
