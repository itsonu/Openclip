"""Fails if the Ollama settings checks let a bad value through or block a good one. Run: python test_local_llm.py"""
import local_llm

ok = local_llm.check_config({"ollama_url": "http://localhost:11434/", "ollama_num_ctx": "8192", "ollama_temperature": "0.2",
                             "ollama_think": "true", "ollama_keep_alive": "30m", "junk": "x"})
assert ok == {"ollama_url": "http://localhost:11434", "ollama_num_ctx": "8192", "ollama_temperature": "0.2",
              "ollama_think": "true", "ollama_keep_alive": "30m"}, ok  # unknown keys dropped, trailing slash and path gone
assert local_llm.check_config({"ollama_keep_alive": "-1"}) == {"ollama_keep_alive": "-1"}
for bad in [{"ollama_url": "ftp://localhost"}, {"ollama_url": "http://evil.example.com:11434"}, {"ollama_url": "http://169.254.169.254"},
            {"ollama_num_ctx": "10"}, {"ollama_num_ctx": "abc"}, {"ollama_temperature": "5"}, {"ollama_temperature": "hot"},
            {"ollama_think": "maybe"}, {"ollama_keep_alive": "forever"}]:
    try:
        local_llm.check_config(bad)
    except ValueError:
        continue
    raise AssertionError(f"accepted {bad}")
print("test_local_llm: all checks passed")
