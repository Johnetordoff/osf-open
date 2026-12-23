

# Local stdio transport. One bounded JSON-RPC message per line, answered in order.
class Frames:
    """Bound UTF-8 frames before decoding. Discard excess bytes through the next LF,
    then resume without dispatching that frame. A rejected frame is None."""

    def __init__(self, maximum=24576):
        self.maximum, self.buffer, self.rejected = maximum, bytearray(), False

    def _append(self, data):
        if self.rejected:
            return
        if len(self.buffer) + len(data) > self.maximum:
            self.buffer.clear()
            self.rejected = True
        else:
            self.buffer.extend(data)

    def _finish(self):
        text = None
        if not self.rejected:
            data = bytes(self.buffer[:-1] if self.buffer.endswith(b"\r") else self.buffer)
            try:
                text = data.decode("utf-8")  # Malformed UTF-8 is rejected, never replaced.
            except UnicodeDecodeError:
                pass
        self.buffer.clear()
        self.rejected = False
        return text

    def feed(self, chunk):
        lines, start = [], 0
        while True:
            end = chunk.find(b"\n", start)
            if end < 0:
                self._append(chunk[start:])
                return lines
            self._append(chunk[start:end])
            lines.append(self._finish())
            start = end + 1

    def close(self):
        return [self._finish()] if self.buffer or self.rejected else []


def answer(text):
    try:
        if text is None:
            raise ValueError("size")
        return dispatch(parse_json(text))
    except Exception:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Invalid or oversized input."}}


def serve(stdin=None, stdout=None):
    stdin, stdout = stdin or sys.stdin.buffer, stdout or sys.stdout.buffer
    read, frames = (stdin.read1 if hasattr(stdin, "read1") else stdin.read), Frames()
    while True:
        chunk = read(65536)
        for text in frames.feed(chunk) if chunk else frames.close():
            out = answer(text)
            if out is not None:
                stdout.write((to_json(out) + "\n").encode("utf-8", "surrogatepass"))
                stdout.flush()
        if not chunk:
            return


if __name__ == "__main__":
    serve()
