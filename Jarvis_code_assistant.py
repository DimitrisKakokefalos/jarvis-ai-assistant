"""
jarvis_code_assistant.py
Code Assistant for JARVIS
Git operations, code analysis, debugging help, and more
"""

import subprocess
import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
import re


class CodeAssistant:
    """
    Advanced code assistance capabilities
    Git operations, code analysis, debugging, and file generation
    """
    
    def __init__(self, default_repo_path: Optional[str] = None):
        self.default_repo_path = Path(default_repo_path) if default_repo_path else Path.cwd()
        self.git_available = self._check_git()
        self.ai_available = self._check_ai()
        
    def _check_git(self) -> bool:
        """Check if git is available"""
        try:
            result = subprocess.run(['git', '--version'], 
                                  capture_output=True, 
                                  text=True,
                                  timeout=5)
            return result.returncode == 0
        except:
            return False
    
    def _check_ai(self) -> bool:
        """Check if AI is available"""
        try:
            import ollama
            return True
        except ImportError:
            return False
    
    # ═══════════════════════════════════════════════════════════════
    # GIT OPERATIONS
    # ═══════════════════════════════════════════════════════════════
    
    def git_status(self, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Get git status"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            result = subprocess.run(
                ['git', 'status', '--short'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                status = result.stdout.strip()
                if not status:
                    return True, "Working tree clean", None
                return True, status, None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git status failed: {e}"
    
    def git_commit(self, message: str, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Commit staged changes"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            # Check if there are staged changes
            status_result = subprocess.run(
                ['git', 'diff', '--cached', '--name-only'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if not status_result.stdout.strip():
                return False, None, "No changes staged for commit"
            
            # Commit
            result = subprocess.run(
                ['git', 'commit', '-m', message],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                return True, result.stdout.strip(), None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git commit failed: {e}"
    
    def git_add(self, files: List[str] = None, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Stage files for commit"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            # If no files specified, add all
            if files is None or len(files) == 0:
                cmd = ['git', 'add', '.']
            else:
                cmd = ['git', 'add'] + files
            
            result = subprocess.run(
                cmd,
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                return True, f"Staged {len(files) if files else 'all'} file(s)", None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git add failed: {e}"
    
    def git_push(self, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Push commits to remote"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            result = subprocess.run(
                ['git', 'push'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return True, "Pushed successfully", None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git push failed: {e}"
    
    def git_pull(self, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Pull changes from remote"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            result = subprocess.run(
                ['git', 'pull'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return True, result.stdout.strip(), None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git pull failed: {e}"
    
    def git_log(self, count: int = 10, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Get recent commit history"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            result = subprocess.run(
                ['git', 'log', f'-{count}', '--oneline', '--decorate'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                return True, result.stdout.strip(), None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git log failed: {e}"
    
    def git_diff(self, repo_path: Optional[str] = None) -> Tuple[bool, Optional[str], Optional[str]]:
        """Show uncommitted changes"""
        if not self.git_available:
            return False, None, "Git not available"
        
        repo = Path(repo_path) if repo_path else self.default_repo_path
        
        try:
            result = subprocess.run(
                ['git', 'diff'],
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if result.returncode == 0:
                diff = result.stdout.strip()
                if not diff:
                    return True, "No uncommitted changes", None
                return True, diff, None
            else:
                return False, None, result.stderr.strip()
                
        except Exception as e:
            return False, None, f"Git diff failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # CODE GENERATION
    # ═══════════════════════════════════════════════════════════════
    
    def generate_code(self, description: str, language: str = "python") -> Tuple[bool, Optional[str], Optional[str]]:
        """Generate code based on description"""
        if not self.ai_available:
            return False, None, "AI not available. Install ollama."
        
        try:
            import ollama
            
            prompt = f"""Write {language} code for the following:

{description}

Provide only the code with minimal comments. No explanations before or after."""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            code = response['message']['content'].strip()
            
            # Remove markdown code blocks if present
            code = re.sub(r'^```\w*\n', '', code)
            code = re.sub(r'\n```$', '', code)
            
            return True, code, None
            
        except Exception as e:
            return False, None, f"Code generation failed: {e}"
    
    def create_script(self, description: str, filename: str, language: str = "python") -> Tuple[bool, Optional[str], Optional[str]]:
        """Generate and save code to file"""
        success, code, error = self.generate_code(description, language)
        
        if not success:
            return False, None, error
        
        try:
            filepath = Path(filename)
            
            # Add shebang for Python scripts
            if language.lower() == "python" and not code.startswith("#!"):
                code = "#!/usr/bin/env python3\n" + code
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(code)
            
            # Make executable on Unix-like systems
            try:
                os.chmod(filepath, 0o755)
            except:
                pass
            
            return True, f"Created {filename}", None
            
        except Exception as e:
            return False, None, f"Failed to save script: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # CODE ANALYSIS
    # ═══════════════════════════════════════════════════════════════
    
    def explain_code(self, code: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """Explain what code does"""
        if not self.ai_available:
            return False, None, "AI not available. Install ollama."
        
        try:
            import ollama
            
            prompt = f"""Explain what this code does in simple terms:

```
{code}
```

Provide a clear, concise explanation."""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            explanation = response['message']['content'].strip()
            return True, explanation, None
            
        except Exception as e:
            return False, None, f"Code explanation failed: {e}"
    
    def debug_code(self, code: str, error_message: str = "") -> Tuple[bool, Optional[str], Optional[str]]:
        """Get debugging help"""
        if not self.ai_available:
            return False, None, "AI not available. Install ollama."
        
        try:
            import ollama
            
            prompt = f"""Help debug this code:

Code:
```
{code}
```

{f'Error: {error_message}' if error_message else ''}

Identify the issue and suggest a fix."""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            debug_help = response['message']['content'].strip()
            return True, debug_help, None
            
        except Exception as e:
            return False, None, f"Debugging help failed: {e}"
    
    def review_code(self, code: str) -> Tuple[bool, Optional[str], Optional[str]]:
        """Review code for improvements"""
        if not self.ai_available:
            return False, None, "AI not available. Install ollama."
        
        try:
            import ollama
            
            prompt = f"""Review this code and suggest improvements:

```
{code}
```

Focus on:
- Code quality
- Best practices
- Potential bugs
- Performance
- Readability"""
            
            response = ollama.chat(
                model='llama3.2:3b',
                messages=[{'role': 'user', 'content': prompt}]
            )
            
            review = response['message']['content'].strip()
            return True, review, None
            
        except Exception as e:
            return False, None, f"Code review failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # FILE OPERATIONS
    # ═══════════════════════════════════════════════════════════════
    
    def analyze_file(self, filepath: str) -> Dict[str, Any]:
        """Analyze a code file"""
        filepath = Path(filepath)
        
        analysis = {
            "filename": filepath.name,
            "extension": filepath.suffix,
            "exists": filepath.exists(),
            "size_bytes": 0,
            "lines": 0,
            "non_empty_lines": 0,
            "comment_lines": 0,
            "language": None,
            "error": None
        }
        
        if not filepath.exists():
            analysis["error"] = "File not found"
            return analysis
        
        try:
            # Detect language
            ext_map = {
                '.py': 'Python',
                '.js': 'JavaScript',
                '.ts': 'TypeScript',
                '.java': 'Java',
                '.cpp': 'C++',
                '.c': 'C',
                '.cs': 'C#',
                '.go': 'Go',
                '.rs': 'Rust',
                '.rb': 'Ruby',
                '.php': 'PHP',
                '.html': 'HTML',
                '.css': 'CSS',
                '.sh': 'Shell',
            }
            analysis["language"] = ext_map.get(filepath.suffix.lower(), "Unknown")
            
            # Read file
            with open(filepath, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            analysis["size_bytes"] = filepath.stat().st_size
            analysis["lines"] = len(lines)
            
            # Count non-empty and comment lines
            comment_chars = {'#', '//', '/*', '*', '<!--'}
            for line in lines:
                stripped = line.strip()
                if stripped:
                    analysis["non_empty_lines"] += 1
                    if any(stripped.startswith(c) for c in comment_chars):
                        analysis["comment_lines"] += 1
            
        except Exception as e:
            analysis["error"] = str(e)
        
        return analysis
    
    def format_file_analysis(self, analysis: Dict[str, Any]) -> str:
        """Format file analysis for display"""
        output = f"📝 CODE FILE ANALYSIS: {analysis['filename']}\n"
        output += "═" * 60 + "\n\n"
        
        if analysis["error"]:
            output += f"❌ Error: {analysis['error']}\n"
            return output
        
        output += f"Language: {analysis['language']}\n"
        output += f"Size: {analysis['size_bytes']:,} bytes\n"
        output += f"Total Lines: {analysis['lines']:,}\n"
        output += f"Code Lines: {analysis['non_empty_lines']:,}\n"
        output += f"Comment Lines: {analysis['comment_lines']:,}\n"
        
        if analysis['non_empty_lines'] > 0:
            comment_ratio = (analysis['comment_lines'] / analysis['non_empty_lines']) * 100
            output += f"Comment Ratio: {comment_ratio:.1f}%\n"
        
        return output
    
    # ═══════════════════════════════════════════════════════════════
    # PROJECT OPERATIONS
    # ═══════════════════════════════════════════════════════════════
    
    def create_project_structure(self, project_name: str, project_type: str = "python") -> Tuple[bool, Optional[str], Optional[str]]:
        """Create a new project with standard structure"""
        try:
            base_path = Path(project_name)
            
            if base_path.exists():
                return False, None, f"Directory {project_name} already exists"
            
            base_path.mkdir(parents=True)
            
            if project_type.lower() == "python":
                # Python project structure
                (base_path / "src").mkdir()
                (base_path / "tests").mkdir()
                (base_path / "docs").mkdir()
                
                # Create files
                (base_path / "README.md").write_text(f"# {project_name}\n\nProject description here.")
                (base_path / "requirements.txt").write_text("")
                (base_path / ".gitignore").write_text("__pycache__/\n*.pyc\n.env\nvenv/\n")
                (base_path / "src" / "__init__.py").write_text("")
                (base_path / "tests" / "__init__.py").write_text("")
                
            elif project_type.lower() in ["javascript", "js", "node"]:
                # JavaScript/Node project structure
                (base_path / "src").mkdir()
                (base_path / "tests").mkdir()
                (base_path / "docs").mkdir()
                
                (base_path / "README.md").write_text(f"# {project_name}\n\nProject description here.")
                (base_path / "package.json").write_text('{\n  "name": "' + project_name + '",\n  "version": "1.0.0"\n}')
                (base_path / ".gitignore").write_text("node_modules/\n.env\ndist/\n")
            
            return True, f"Created {project_type} project: {project_name}", None
            
        except Exception as e:
            return False, None, f"Project creation failed: {e}"
    
    # ═══════════════════════════════════════════════════════════════
    # UTILITY FUNCTIONS
    # ═══════════════════════════════════════════════════════════════
    
    def get_capabilities(self) -> Dict[str, bool]:
        """Get available capabilities"""
        return {
            "git_operations": self.git_available,
            "code_generation": self.ai_available,
            "code_analysis": self.ai_available,
            "debugging_help": self.ai_available,
            "file_operations": True,
            "project_creation": True
        }


# ═══════════════════════════════════════════════════════════════
# STANDALONE TEST
# ═══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    print("=" * 60)
    print("💻 JARVIS CODE ASSISTANT - TEST")
    print("=" * 60)
    
    assistant = CodeAssistant()
    
    # Show capabilities
    print("\n🔍 Available Capabilities:")
    caps = assistant.get_capabilities()
    for feature, available in caps.items():
        status = "✓" if available else "✗"
        print(f"  {status} {feature}")
    
    print("\n" + "=" * 60)
    print("📝 Example Commands:")
    print("=" * 60)
    print("""
# Git operations:
success, output, error = assistant.git_status()
success, output, error = assistant.git_add()
success, output, error = assistant.git_commit("Initial commit")

# Code generation:
success, code, error = assistant.generate_code("function to sort a list", "python")

# Code analysis:
success, explanation, error = assistant.explain_code("def hello(): print('hi')")

# Create project:
success, msg, error = assistant.create_project_structure("my_project", "python")
    """)
    
    print("=" * 60)
    print("✅ Code assistant initialized and ready!")