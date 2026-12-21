
from http.server import BaseHTTPRequestHandler, HTTPServer
import subprocess
import json


class FFmpegHandler(BaseHTTPRequestHandler):

    def do_POST(self):
        # Read the request body
        content_length = int(self.headers["Content-Length"])
        data = json.loads(self.rfile.read(content_length))

        input_path = data["input"]
        output_path = data["output"]
        pixel_format = data["pixel_format"]

        try:
            # Execute FFmpeg
            subprocess.run(
                [
                    "ffmpeg", "-y", "-v", "error",
                    "-i", input_path,
                    "-pix_fmt", pixel_format,
                    output_path
                ],
                check=True
            )

            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"Success")

        except subprocess.CalledProcessError:
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b"FFmpeg processing failed")


server = HTTPServer(("0.0.0.0", 9000), FFmpegHandler)
print("FFmpeg server listening on port 9000", flush=True)
server.serve_forever()
