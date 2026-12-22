"""Build the portable demo or serve it with server-side booking validation."""
import argparse
from dataclasses import asdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path

from scheduler import book_exam_slot, create_exam_data

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "web"


def catalog(data):
    return {
        "students": [asdict(s) for s in data.students],
        "sessions": [
            dict(id=s.session_id, code=s.subject.code, name=s.subject.name,
                 dept=s.subject.department, course=s.subject.course, slot=s.time_slot.id, date=s.time_slot.date,
                 start=s.time_slot.start_time, end=s.time_slot.end_time,
                 location=s.location_label, seats=s.seat_limit)
            for s in data.sessions
        ],
    }


def validate(data, rows):
    if not isinstance(rows, list) or len(rows) > sum(s.seat_limit for s in data.sessions):
        raise ValueError("Invalid booking list")
    index = {s.session_id: s for s in data.sessions}
    bookings = []
    for row in rows:
        if not isinstance(row, list) or len(row) != 2:
            raise ValueError("Invalid booking")
        student, session = row
        if not isinstance(student, str) or not isinstance(session, str) or session not in index:
            raise ValueError("Unknown session or student")
        book_exam_slot(student, index[session].subject.code, session, data, bookings)
    return [asdict(b) for b in bookings]


def build(data, server=False):
    template = (WEB / "template.html").read_text(encoding="utf-8")
    dataset = json.dumps(dict(catalog(data), server=server)).replace("<", r"\u003c")
    return template.replace("/*STYLES*/", (WEB / "style.css").read_text(encoding="utf-8")).replace(
        "/*LOGIC*/", (WEB / "app.js").read_text(encoding="utf-8")
    ).replace("/*DATA*/", dataset)


def handler(data):
    class App(BaseHTTPRequestHandler):
        def reply(self, payload, status=200, mime="application/json"):
            body = payload.encode()
            self.send_response(status)
            self.send_header("Content-Type", mime + "; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self.reply(build(data, True), mime="text/html")
            elif self.path == "/api/schedule":
                self.reply(json.dumps(catalog(data)))
            else:
                self.send_error(404)

        def do_POST(self):
            if self.path != "/api/validate":
                return self.send_error(404)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                if not 0 < n <= 16384:
                    raise ValueError("Invalid request size")
                self.reply(json.dumps(validate(data, json.loads(self.rfile.read(n)))))
            except (ValueError, RecursionError) as err:
                self.reply(json.dumps({"error": str(err)}), 400)

    return App


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", type=Path, help="Write a standalone HTML file")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    data = create_exam_data(ROOT / "data/sample_input.json")
    if args.build:
        args.build.write_text(build(data), encoding="utf-8")
    else:
        with ThreadingHTTPServer(("127.0.0.1", args.port), handler(data)) as app:
            print(f"Open http://127.0.0.1:{args.port}")
            app.serve_forever()
