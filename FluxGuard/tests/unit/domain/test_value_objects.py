import pytest
from app.core.domain.exceptions import InvalidValueObjectError
from app.core.domain.value_objects import IpAddress


def test_ip_address_normalizes_ipv4_and_ipv6() -> None:
    ipv4 = IpAddress("192.168.1.1")
    ipv6 = IpAddress("2001:0db8:0000:0000:0000:0000:0000:0001")

    assert ipv4.value == "192.168.1.1"
    assert str(ipv4) == "192.168.1.1"
    assert ipv6.value == "2001:db8::1"


@pytest.mark.parametrize("raw_ip", ["", "not-an-ip", "999.999.999.999", "1.2.3"])
def test_ip_address_rejects_invalid_values(raw_ip: str) -> None:
    with pytest.raises(InvalidValueObjectError):
        IpAddress(raw_ip)
