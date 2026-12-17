from pathlib import Path

src = Path(r"C:\ProyectoTikTok\src\historia.py")
code = src.read_text(encoding="utf-8")

old = (
    "        req = LLMRequest(\n"
    "            step_name=\"sugerir_ideas\",\n"
    "            messages=mensajes,\n"
    "            json_schema={\n"
    "                \"type\": \"object\",\n"
    "                \"required\": [\"ideas\"],\n"
    "                \"properties\": {\n"
    "                    \"ideas\": {\"type\": \"array\", \"items\": {\"type\": \"string\"}, \"minItems\": 3, \"maxItems\": 3}\n"
    "                },\n"
    "            },\n"
    "            max_output_tokens=300,\n"
    "            temperature=0.9,\n"
    "        )\n"
    "        resp = _orch.call(req)"
)

new = (
    "        _sys_msg = next((m[\"content\"] for m in mensajes if m[\"role\"] == \"system\"), \"\")\n"
    "        _usr_msg = next((m[\"content\"] for m in mensajes if m[\"role\"] == \"user\"), \"\")\n"
    "        req = LLMRequest(\n"
    "            step_name=\"sugerir_ideas\",\n"
    "            system=_sys_msg,\n"
    "            prompt=_usr_msg,\n"
    "            json_schema={\n"
    "                \"type\": \"object\",\n"
    "                \"required\": [\"ideas\"],\n"
    "                \"properties\": {\n"
    "                    \"ideas\": {\"type\": \"array\", \"items\": {\"type\": \"string\"}, \"minItems\": 3, \"maxItems\": 3}\n"
    "                },\n"
    "            },\n"
    "            max_output_tokens=300,\n"
    "            temperature=0.9,\n"
    "        )\n"
    "        resp = _orch.call(req)"
)

if old in code:
    code = code.replace(old, new)
    src.write_text(code, encoding="utf-8")
    print("OK")
else:
    print("PATTERN NOT FOUND")
    # Show context
    idx = code.find("step_name=\"sugerir_ideas\"")
    print(repr(code[idx-50:idx+200]))
