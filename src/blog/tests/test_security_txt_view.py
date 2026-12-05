from datetime import datetime


URL = "/.well-known/security.txt"


def test_security_txt_get(client):
    response = client.get(URL)
    assert response.status_code == 200
    assert response.headers["Content-Type"] == "text/plain; charset=utf-8"
    assert set(response.headers["Cache-Control"].split(", ")) == {
        "public",
        "max-age=3600",
    }

    fields = {}
    for line in response.getvalue().decode("utf-8").splitlines():
        if line and not line.startswith("#"):
            name, value = line.split(": ", 1)
            fields.setdefault(name, []).append(value)

    assert any(
        contact.startswith("mailto:") and contact.removeprefix("mailto:").strip()
        for contact in fields["Contact"]
    )
    assert fields["Preferred-Languages"] == ["en"]
    [expires] = fields["Expires"]
    assert datetime.fromisoformat(expires).utcoffset() is not None


def test_security_txt_head(client):
    response = client.head(URL)
    assert response.status_code == 200
    assert response.getvalue() == b""


def test_security_txt_post_not_allowed(client):
    assert client.post(URL).status_code == 405
