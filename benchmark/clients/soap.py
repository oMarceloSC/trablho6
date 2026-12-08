from requests import Session
from zeep import Client
from zeep.helpers import serialize_object
from zeep.transports import Transport


class MeasuredTransport(Transport):
    response_size = 0

    def post(self, address, message, headers):
        response = super().post(address, message, headers)
        self.response_size = len(response.content)
        return response


def serialize(value):
    if isinstance(value, list):
        return [serialize(item) for item in value]
    if isinstance(value, dict) and "music_ids" in value:
        value["music_ids"] = next(iter(value["music_ids"].values()))
    return value


class SoapClient:
    def __init__(self, address: str):
        session = Session()
        session.trust_env = False
        self.transport = MeasuredTransport(session=session, timeout=30, operation_timeout=30)
        self.client = Client(f"http://{address}/?wsdl", transport=self.transport)

    @property
    def response_size(self) -> int:
        return self.transport.response_size

    def call(self, operation: str, **values):
        self.transport.response_size = 0
        if "music_ids" in values:
            values["music_ids"] = {"integer": values["music_ids"]}
        response = getattr(self.client.service, operation)(**values)
        if response is None and operation.startswith("List"):
            return []
        return serialize(serialize_object(response))

    def close(self):
        self.transport.session.close()
