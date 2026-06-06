import logging
import os
import sys
import tempfile
from urllib.parse import urlparse
import requests
from flask import Request, make_response, jsonify

try:
    import zcatalyst_sdk
except ImportError:
    zcatalyst_sdk = None

# Allow importing project modules (e.g., rag_llm.py) from workspace root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

try:
    import rag_llm
except Exception as import_err:
    rag_llm = None

_VECTORDb = None


def _ensure_kb(logger: logging.Logger):
    global _VECTORDb
    if _VECTORDb is None and rag_llm is not None:
        try:
            docs_dir = os.environ.get("RAG_DOCS_DIR", os.path.join(PROJECT_ROOT, "data"))
            _VECTORDb = rag_llm.build_knowledge_base(docs_dir)
            logger.info("Knowledge base initialized")
        except Exception as e:
            logger.exception("Failed to build knowledge base: %s", e)


def _download_to_temp(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("Invalid URL")
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    suffix = os.path.splitext(parsed.path)[1] or ".pdf"
    fd, tmp_path = tempfile.mkstemp(suffix=suffix)
    os.close(fd)
    with open(tmp_path, "wb") as f:
        f.write(resp.content)
    return tmp_path


def _initialize_catalyst_safe():
    """
    Initialize Zoho Catalyst only if running inside Catalyst environment.
    If running locally (e.g., python main.py), return None.
    """
    if zcatalyst_sdk is None:
        print("zcatalyst_sdk not installed — running in local mode.")
        return None

    try:
        # Catalyst functions automatically include headers in their environment
        if os.environ.get("CATALYST_ENVIRONMENT") == "production":
            app = zcatalyst_sdk.initialize()
            print("Catalyst initialized in production mode.")
            return app
        else:
            # Local execution — skip Catalyst initialization
            print("Running locally — skipping Catalyst initialization.")
            return None
    except Exception as e:
        print(f"Skipping Catalyst initialization (local run): {e}")
        return None


def handler(request: Request):
    logger = logging.getLogger()
    app = _initialize_catalyst_safe()

    if request.path == "/":
        response = make_response(jsonify({
            'status': 'success',
            'message': 'Hello from main.py'
        }), 200)
        return response

    elif request.path == "/cache":
        if not app:
            return jsonify({'status': 'error', 'message': 'Catalyst not initialized (local mode)'}), 500

        default_segment = app.cache().segment()
        insert_resp = default_segment.put('Name', 'DefaultName')
        logger.info('Inserted cache : ' + str(insert_resp))
        get_resp = default_segment.get('Name')
        return jsonify(get_resp), 200

    elif request.path == "/process":
        if rag_llm is None:
            response = make_response(jsonify({
                'status': 'error',
                'message': 'rag_llm module not available'
            }), 500)
            return response

        _ensure_kb(logger)

        try:
            # Accept JSON or form data
            data = None
            try:
                data = request.get_json(silent=True) or {}
            except Exception:
                data = {}
            if not data and hasattr(request, 'form'):
                data = dict(request.form)

            pdf_url = (data.get('pdf_url') or '').strip() if isinstance(data, dict) else ''
            pdf_path = (data.get('pdf_path') or '').strip() if isinstance(data, dict) else ''

            if pdf_url:
                tmp_file = _download_to_temp(pdf_url)
                try:
                    result = rag_llm.process_application(tmp_file, _VECTORDb)
                finally:
                    try:
                        os.remove(tmp_file)
                    except Exception:
                        pass
            elif pdf_path and os.path.exists(pdf_path):
                result = rag_llm.process_application(pdf_path, _VECTORDb)
            else:
                response = make_response(jsonify({
                    'status': 'error',
                    'message': 'Provide pdf_url or valid pdf_path'
                }), 400)
                return response

            return make_response(jsonify({
                'status': 'success',
                'data': result
            }), 200)

        except Exception as e:
            logger.exception("/process failed: %s", e)
            response = make_response(jsonify({
                'status': 'error',
                'message': str(e)
            }), 500)
            return response

    else:
        response = make_response('Unknown path')
        response.status_code = 400
        return response


if __name__ == "__main__":
    # CLI mode: run processing on a local PDF path
    import argparse
    import json as _json

    parser = argparse.ArgumentParser(description="Run PDF processing via rag_llm (CLI)")
    parser.add_argument(
        "--pdf-path",
        type=str,
        default=r"C:\\Users\\vijay\\Downloads\\WhatsApp Image 2025-10-09 at 18.36.53_668826bc.pdf",
        help="Absolute path to the local PDF file to process",
    )
    parser.add_argument(
        "--docs-dir",
        type=str,
        default=os.environ.get("RAG_DOCS_DIR", os.path.join(PROJECT_ROOT, "data")),
        help="Folder containing .txt docs to build the knowledge base",
    )
    args = parser.parse_args()

    if rag_llm is None:
        print("rag_llm module not available. Ensure 'rag_llm.py' is present and importable.")
        sys.exit(1)

    if not os.path.exists(args.pdf_path):
        print(f"PDF not found: {args.pdf_path}")
        sys.exit(2)

    try:
        vectordb = rag_llm.build_knowledge_base(args.docs_dir)
        result = rag_llm.process_application(args.pdf_path, vectordb)
        print(_json.dumps({"status": "success", "data": result}, indent=2, ensure_ascii=False))
    except Exception as e:
        logging.getLogger().exception("CLI processing failed: %s", e)
        print(_json.dumps({"status": "error", "message": str(e)}))
        sys.exit(3)
