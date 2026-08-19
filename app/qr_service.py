import base64
from io import BytesIO

import qrcode


class QRCodeService:
    def make_data_url(self, text: str) -> str:
        image = qrcode.make(text)
        buffer = BytesIO()
        image.save(buffer, format="PNG")
        encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
