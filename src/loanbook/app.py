"""HTTP API for the equipment loan service."""

import os

from flask import Flask, jsonify, request

from loanbook.items import get_item, list_items
from loanbook.loans import LoanConflict, LoanError, LoanStore, parse_date


def create_app():
    app = Flask(__name__)
    store = LoanStore()

    @app.get("/health")
    def health():
        """Health check: always UP while the service runs."""
        return jsonify(status="UP")

    @app.get("/version")
    def version():
        """The deployed version, from the APP_VERSION environment variable."""
        return jsonify(version=os.environ.get("APP_VERSION", "dev"))

    @app.get("/items")
    def items():
        """All items, or the items of one lab (?lab=COM1)."""
        return jsonify(list_items(request.args.get("lab")))

    @app.get("/loans")
    def loans():
        """All loans, or the loans of one borrower (?borrower=name)."""
        return jsonify([loan.to_dict() for loan in store.find(request.args.get("borrower"))])

    @app.post("/loans")
    def borrow():
        """Borrow an item. Body: item_id, borrower, start, days."""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="send a JSON object"), 400
        item_id = data.get("item_id")
        if not isinstance(item_id, str) or get_item(item_id) is None:
            return jsonify(error="item not found"), 404
        try:
            loan = store.borrow(
                item_id,
                str(data.get("borrower", "")),
                parse_date(data.get("start"), "start"),
                data.get("days"),
            )
        except LoanConflict as exc:
            return jsonify(error=str(exc)), 409
        except LoanError as exc:
            return jsonify(error=str(exc)), 400
        return jsonify(loan.to_dict()), 201

    @app.post("/loans/<loan_id>/return")
    def return_item(loan_id):
        """Return an item. Body: returned (a date)."""
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            return jsonify(error="send a JSON object"), 400
        try:
            loan = store.return_item(loan_id, parse_date(data.get("returned"), "returned"))
        except KeyError:
            return jsonify(error="loan not found"), 404
        except LoanError as exc:
            return jsonify(error=str(exc)), 400
        return jsonify(loan.to_dict())

    return app


app = create_app()
