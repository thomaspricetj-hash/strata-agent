"""Test all agent skills"""
import sys
sys.path.insert(0, 'D:/agent')
from strata_agent.plugins.skills_plugin import SkillsPlugin

s = SkillsPlugin()
skills = s.run({})
print("Loaded skills:", skills['skills'])
print("Count:", len(skills['skills']))

# Test each category
tests = [
    ('explain_code', lambda: s.explain_code('D:/agent/README.md')),
    ('generate_function', lambda: s.generate_function('add two numbers')),
    ('analyze_stacktrace', lambda: s.analyze_stacktrace('Traceback...')),
    ('refactor_readability', lambda: s.refactor_readability('D:/agent/README.md')),
    ('generate_unit_tests', lambda: s.generate_unit_tests('D:/agent/README.md')),
    ('create_dockerfile', lambda: s.create_dockerfile('python')),
    ('search_files', lambda: s.search_files('D:/agent', '*.py')),
    ('detect_vulnerabilities', lambda: s.detect_vulnerabilities('D:/agent')),
    ('generate_sql', lambda: s.generate_sql('users')),
    ('generate_readme', lambda: s.generate_readme('D:/agent')),
]
for name, fn in tests:
    try:
        res = fn()
        print(f"{name}: OK -> {str(res)[:80]}")
    except Exception as e:
        print(f"{name}: FAIL -> {e}")

print("All skills tested")
