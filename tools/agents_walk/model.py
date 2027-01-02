"""Stands in for the model behind a real harness, on loopback. A course, which is a plain Python function, says what the model does.

The harness itself is real: it offers the tools, starts Platelet's bridge, makes the calls and hands over what came back, in the
words of the interface that its maker's models have. No model takes part, so nothing here shows what one would decide.
"""
import base64, json, queue, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = 9911


class Answer:
    """What the harness told its model about one call."""

    def __init__(self, text, pictures):
        self.text, self.pictures = text, pictures

    def data(self):
        return json.JSONDecoder().raw_decode(self.text, self.text.index("{"))[0]


def of_data_url(url):
    return base64.b64decode(url.split(",", 1)[1])


# Each interface: what came back for each call, which tools the harness offers, and how to reply.

class Chat:
    """OpenAI's chat completions, which OpenCode and Pi speak to a provider of one's own."""

    def results(self, body):
        found, last = {}, None
        for m in body["messages"]:
            content = m.get("content") or ""
            parts = [{"type": "text", "text": content}] if isinstance(content, str) else content
            pictures = [of_data_url(p["image_url"]["url"]) for p in parts if p["type"] == "image_url"]
            text = "".join(p.get("text", "") for p in parts)
            if m["role"] == "tool":
                last = found[m["tool_call_id"]] = Answer(text, pictures)
            elif m["role"] == "user" and last:
                # This interface has no pictures in the result of a tool, so they follow as if the person had sent them.
                last.pictures += pictures
            else:
                last = None
        return found

    def names(self, body):
        return [t["function"]["name"] for t in body.get("tools", [])]

    def reply(self, body, number, name, arguments, words):
        base = {"id": number, "object": "chat.completion.chunk", "created": 1, "model": "none"}
        delta = {"role": "assistant", "content": words} if words is not None else {"role": "assistant", "tool_calls": [
            {"index": 0, "id": number, "type": "function", "function": {"name": name, "arguments": json.dumps(arguments)}}]}
        why = "stop" if words is not None else "tool_calls"
        yield None, {**base, "choices": [{"index": 0, "delta": delta, "finish_reason": None}]}
        yield None, {**base, "choices": [{"index": 0, "delta": {}, "finish_reason": why}], "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}}
        yield None, "[DONE]"


class Responses:
    """OpenAI's responses, which Codex speaks."""

    def results(self, body):
        found = {}
        for item in body["input"]:
            if item.get("type") == "function_call_output":
                output = item["output"]
                parts = [{"type": "input_text", "text": output}] if isinstance(output, str) else output
                found[item["call_id"]] = Answer("".join(p.get("text", "") for p in parts),
                                                [of_data_url(p["image_url"]) for p in parts if p["type"] == "input_image"])
        return found

    def names(self, body):
        names = []
        for t in body.get("tools", []):
            names += [f"{t['name']}/{inner['name']}" for inner in t["tools"]] if t["type"] == "namespace" else [t.get("name", "")]
        return names

    def reply(self, body, number, name, arguments, words):
        if words is not None:
            item = {"type": "message", "id": number, "role": "assistant", "content": [{"type": "output_text", "text": words}]}
        else:
            space, _, tool = name.rpartition("/")
            item = {"type": "function_call", "id": f"f{number}", "call_id": number, "name": tool, "arguments": json.dumps(arguments), **({"namespace": space} if space else {})}
        whole = {"id": f"r{number}", "object": "response", "status": "in_progress", "output": []}
        yield "response.created", {"type": "response.created", "response": whole}
        yield "response.output_item.done", {"type": "response.output_item.done", "output_index": 0, "item": item}
        yield "response.completed", {"type": "response.completed", "response": {**whole, "status": "completed", "output": [item],
                                     "usage": {"input_tokens": 1, "output_tokens": 1, "total_tokens": 2}}}


class Messages:
    """Anthropic's messages, which Claude Code speaks."""

    def results(self, body):
        found = {}
        for m in body["messages"]:
            for block in m["content"] if isinstance(m["content"], list) else []:
                if block["type"] == "tool_result":
                    parts = block.get("content") or ""
                    parts = [{"type": "text", "text": parts}] if isinstance(parts, str) else parts
                    found[block["tool_use_id"]] = Answer("".join(p.get("text", "") for p in parts),
                                                         [base64.b64decode(p["source"]["data"]) for p in parts if p["type"] == "image"])
        return found

    def names(self, body):
        return [t["name"] for t in body.get("tools", [])]

    def reply(self, body, number, name, arguments, words):
        if words is not None:
            block, delta = {"type": "text", "text": ""}, {"type": "text_delta", "text": words}
        else:
            block, delta = {"type": "tool_use", "id": number, "name": name, "input": {}}, {"type": "input_json_delta", "partial_json": json.dumps(arguments)}
        yield "message_start", {"type": "message_start", "message": {"id": f"m{number}", "type": "message", "role": "assistant", "model": body["model"],
                                "content": [], "stop_reason": None, "usage": {"input_tokens": 1, "output_tokens": 1}}}
        yield "content_block_start", {"type": "content_block_start", "index": 0, "content_block": block}
        yield "content_block_delta", {"type": "content_block_delta", "index": 0, "delta": delta}
        yield "content_block_stop", {"type": "content_block_stop", "index": 0}
        yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn" if words is not None else "tool_use"}, "usage": {"output_tokens": 1}}
        yield "message_stop", {"type": "message_stop"}


class Gemini:
    """Google's generateContent, which Antigravity speaks. A result without a number is known by its place."""

    def results(self, body):
        found, last = {}, None
        for m in body["contents"]:
            for part in m["parts"]:
                if "functionResponse" in part:
                    told = part["functionResponse"]
                    inside = told.get("response", {})
                    text = inside["output"] if isinstance(inside.get("output"), str) else json.dumps(inside, ensure_ascii=False)
                    last = Answer(text, [base64.b64decode(p["inlineData"]["data"]) for p in told.get("parts", []) if "inlineData" in p])
                    found[told.get("id") or f"call_{len(found) + 1}"] = last
                elif "inlineData" in part and last:
                    last.pictures.append(base64.b64decode(part["inlineData"]["data"]))
        return found

    def names(self, body):
        return [f["name"] for t in body.get("tools", []) for f in t.get("functionDeclarations", [])]

    def reply(self, body, number, name, arguments, words):
        part = {"text": words} if words is not None else {"functionCall": {"id": number, "name": name, "args": arguments}}
        yield None, {"candidates": [{"index": 0, "content": {"role": "model", "parts": [part]}, "finishReason": "STOP"}],
                     "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1, "totalTokenCount": 2}, "modelVersion": "none"}


def interface(path):
    for part, kind in (("chat/completions", Chat), ("/responses", Responses), ("/v1/messages", Messages), ("enerateContent", Gemini)):
        if part in path:
            return kind()
    return None


class Model:
    """One conversation at a time. The course calls `call` and `say`, and each waits for what the harness makes of it."""

    def __init__(self, client, course, log):
        self.client, self.log, self.lock = client, log, threading.Lock()
        self.steps, self.heard = queue.Queue(), queue.Queue()
        self.pending, self.count = None, 0
        threading.Thread(target=self.live, args=(course,), daemon=True).start()

    def live(self, course):
        self.heard.get()
        course(self)

    # ---- for the course

    def call(self, tool, **arguments):
        self.steps.put(("call", tool, arguments))
        answer = self.heard.get()
        if not answer.pictures and (more := self.client.opens(answer.text)):
            self.steps.put(("call", *more))
            answer.pictures = self.heard.get().pictures
        with open(self.log, "a") as f:
            f.write(json.dumps({"at": round(time.time(), 3), "tool": tool, "arguments": arguments, "answer": answer.text, "pictures": [len(p) for p in answer.pictures]}) + "\n")
        return answer

    def say(self, words):
        """Ends the turn. Comes back once the person has written again."""
        self.steps.put(("say", words, None))
        self.heard.get()

    # ---- for the harness

    def take(self, kind, body):
        """The next step, or the same one again for a harness that asks twice."""
        with self.lock:
            if self.pending and self.pending[0] == "call":
                answer = kind.results(body).get(self.pending[3])
                if answer is None:
                    return self.pending
                self.heard.put(answer)
            else:
                self.heard.put(None)
            what, first, arguments = self.steps.get()
            self.count += what == "call"
            self.pending = (what, first, arguments, f"call_{self.count}")
            return self.pending


def serve(desk, log):
    """`desk` has the client, and takes each request to the conversation of the moment."""
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def start(self, kind):
            self.send_response(200)
            self.send_header("content-type", kind)
            self.end_headers()

        def do_GET(self):
            self.start("application/json")
            self.wfile.write(b'{"data":[],"models":[]}')

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["content-length"])) or b"{}")
            kind = interface(self.path)
            names = kind.names(body) if kind else []
            with open(log, "a") as f:
                f.write(f"{time.time():.3f} {self.path} tools {len(names)} {[n for n in names if 'desktop' in n or 'mcp' in n][:3]}\n")
            if not kind or "count_tokens" in self.path:
                self.start("application/json")
                self.wfile.write(b'{"input_tokens":1}')
                return
            # A harness also asks its model for a title and the like, and offers no tools then.
            what, first, arguments, number = desk.take(kind, body) if names else ("say", "Tidy up", None, "side")
            name, words = None, first
            if what == "call":
                (name, arguments), words = desk.client.call(first, arguments, names), None
            parts = kind.reply(body, number, name, arguments, words)
            if isinstance(kind, Gemini) and "stream" not in self.path:
                self.start("application/json")
                self.wfile.write(json.dumps(next(parts)[1]).encode())
                return
            self.start("text/event-stream")
            for event, data in parts:
                text = data if isinstance(data, str) else json.dumps(data)
                self.wfile.write(((f"event: {event}\n" if event else "") + f"data: {text}\n\n").encode())
                self.wfile.flush()

    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
