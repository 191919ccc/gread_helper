import importlib
import logging
import os
import re
import tempfile
import traceback
import uuid

from flask import Blueprint, current_app, jsonify, render_template, request

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

bp = Blueprint("routes", __name__)

multiModel_llm = None
processor = None
search_engine = None
startup_errors = []


def _record_startup_error(message: str, exc: Exception) -> None:
    detail = f"{message}: {exc}"
    startup_errors.append(detail)
    logger.error(detail)
    traceback.print_exc()


try:
    from models.my_llm import multiModel_llm
except Exception as exc:
    _record_startup_error("Failed to import models.my_llm", exc)

try:
    from utils.document_processor import DocumentProcessor

    processor = DocumentProcessor()
except Exception as exc:
    _record_startup_error("Failed to initialize DocumentProcessor", exc)

try:
    search_engine_module = importlib.import_module("utils.search_engine")
    search_engine = search_engine_module.SearchEngine()
except Exception as exc:
    _record_startup_error("Failed to initialize SearchEngine", exc)


def _service_unavailable(message: str):
    response = jsonify({"error": message, "startup_errors": startup_errors})
    response.status_code = 503
    return response


def _require_component(component, message: str):
    if component is None:
        logger.warning("Request rejected because dependency is unavailable: %s", message)
        return _service_unavailable(message)
    return None


def _extract_page_content(result) -> str:
    if isinstance(result, dict):
        return result.get("page_content", "")
    return getattr(result, "page_content", "")


def _extract_metadata(result):
    if isinstance(result, dict):
        return result.get("metadata", {})
    return getattr(result, "metadata", {})


def _compact_evaluation(evaluation):
    """
    统一收敛 AI 评审结果，只返回 score/comment，避免把原文误当评语。
    """
    default_score = 60
    default_comment = "评语生成异常，请重试"

    if not isinstance(evaluation, dict):
        return {"score": default_score, "comment": default_comment}

    raw_score = evaluation.get("score")
    score = default_score
    try:
        if isinstance(raw_score, (int, float)):
            score = int(round(raw_score))
        elif isinstance(raw_score, str) and raw_score.strip().isdigit():
            score = int(raw_score.strip())
    except Exception:
        score = default_score
    score = max(0, min(100, score))

    comment = str(evaluation.get("comment") or "").strip()
    if not comment:
        comment = str(evaluation.get("evaluation") or "").strip()
    if not comment:
        comment = ""

    comment = re.sub(r"\s+", " ", comment).strip()
    extracted = _extract_summary_comment(comment)
    if extracted:
        comment = extracted
    elif len(comment) > 220 and ("实验目的" in comment or "实验任务" in comment or "SQL" in comment):
        comment = ""
    elif len(comment) > 220:
        comment = comment[:220] + "..."

    if not comment or "评语生成异常" in comment:
        comment = _fallback_comment_by_score(score)

    return {"score": score, "comment": comment}


def _extract_summary_comment(text: str) -> str:
    if not text:
        return ""
    # 优先提取“总结/结论/建议”等短句
    patterns = [
        r"(?:批阅总结|总结|结论|总体评价)[:：]\s*([^。！？\n]{8,120})",
        r"(?:改进建议|建议)[:：]\s*([^。！？\n]{8,120})",
    ]
    for p in patterns:
        m = re.search(p, text, re.IGNORECASE)
        if m:
            cleaned = m.group(1).strip()
            cleaned = re.sub(r"[#*`>\-]+", "", cleaned).strip()
            cleaned = re.sub(r"\s+", " ", cleaned)
            if len(cleaned) > 120:
                cleaned = cleaned[:120] + "..."
            return cleaned
    return ""


def _fallback_comment_by_score(score: int) -> str:
    if score >= 90:
        return "内容完整、逻辑清晰，已达到优秀水平；建议补充少量数据或案例以进一步增强说服力。"
    if score >= 80:
        return "整体表现良好，核心内容基本到位；建议加强关键论证和细节说明。"
    if score >= 70:
        return "已基本合格，结构较清晰；建议补充薄弱章节并优化表述准确性。"
    if score >= 60:
        return "达到合格线，但完整性与逻辑性仍需提升；建议修改后再提交复核。"
    return "当前未达标，建议按评分标准逐项补齐核心内容后再进行评审。"


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/api/upload", methods=["POST"])
def upload_file():
    dependency_error = _require_component(processor, "Document processor is unavailable")
    if dependency_error:
        return dependency_error

    dependency_error = _require_component(search_engine, "Search engine is unavailable")
    if dependency_error:
        return dependency_error

    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    filename = f"{uuid.uuid4()}_{file.filename}"
    filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    try:
        chunks = processor.process_document(filepath)
        search_engine.add_document(filename, chunks)
        return jsonify({"message": "File uploaded and processed successfully", "filename": filename})
    except Exception as exc:
        return jsonify({"error": f"Error processing file: {exc}"}), 500


@bp.route("/api/evaluate/paper", methods=["POST"])
def evaluate_paper():
    dependency_error = _require_component(processor, "Document processor is unavailable")
    if dependency_error:
        return dependency_error

    if "file" not in request.files:
        return jsonify({"error": "No file part"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No selected file"}), 400

    temp_file_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as temp_file:
            file.save(temp_file)
            temp_file_path = temp_file.name

        evaluation = processor.evaluate_graduation_paper(temp_file_path, original_filename=file.filename)
        compact = _compact_evaluation(evaluation)
        response = jsonify(
            {
                "message": "Paper evaluated successfully",
                "filename": file.filename,
                "evaluation": compact,
            }
        )
        response.headers.add("Content-Type", "application/json; charset=utf-8")
        return response
    except Exception as exc:
        return jsonify({"error": f"Error evaluating paper: {exc}"}), 500
    finally:
        if temp_file_path and os.path.exists(temp_file_path):
            os.remove(temp_file_path)


@bp.route("/api/chat", methods=["POST"])
def chat():
    dependency_error = _require_component(search_engine, "Search engine is unavailable")
    if dependency_error:
        return dependency_error

    dependency_error = _require_component(multiModel_llm, "LLM service is unavailable")
    if dependency_error:
        return dependency_error

    data = request.get_json(silent=True) or {}
    query = data.get("query", "")

    if not query:
        return jsonify({"error": "No query provided"}), 400

    try:
        search_results = search_engine.search(query, k=3)
        context = "\n".join(
            [
                f"[Document Chunk {index + 1}]: {_extract_page_content(result)}"
                for index, result in enumerate(search_results)
                if _extract_page_content(result)
            ]
        )

        full_prompt = f"Context: {context}\n\nQuestion: {query}\n\nAnswer:" if context else query
        messages = [{"role": "user", "content": full_prompt}]
        response = multiModel_llm.invoke(messages)
        return jsonify({"response": response.content, "context": context})
    except Exception as exc:
        return jsonify({"error": f"Error generating response: {exc}"}), 500


@bp.route("/api/models", methods=["GET"])
def get_models():
    dependency_error = _require_component(multiModel_llm, "LLM service is unavailable")
    if dependency_error:
        return dependency_error

    return jsonify({"models": ["qwen2.5-omni-7b"]})


@bp.route("/api/search", methods=["POST"])
def search():
    dependency_error = _require_component(search_engine, "Search engine is unavailable")
    if dependency_error:
        return dependency_error

    data = request.get_json(silent=True) or {}
    query = data.get("query", "")

    if not query:
        return jsonify({"error": "No query provided"}), 400

    try:
        results = search_engine.search(query, k=5)
        search_results = [
            {"content": _extract_page_content(result), "metadata": _extract_metadata(result)}
            for result in results
        ]
        return jsonify({"results": search_results})
    except Exception as exc:
        return jsonify({"error": f"Error searching: {exc}"}), 500


@bp.route("/api/documents", methods=["GET"])
def get_documents():
    try:
        upload_dir = current_app.config["UPLOAD_FOLDER"]
        documents = []

        if os.path.exists(upload_dir):
            for filename in os.listdir(upload_dir):
                filepath = os.path.join(upload_dir, filename)
                if not os.path.isfile(filepath):
                    continue

                file_stats = os.stat(filepath)
                original_filename = filename.split("_", 1)[1] if "_" in filename else filename
                _, extension = os.path.splitext(original_filename)
                documents.append(
                    {
                        "filename": filename,
                        "original_filename": original_filename,
                        "size": file_stats.st_size,
                        "upload_time": file_stats.st_ctime,
                        "extension": extension.lstrip("."),
                    }
                )

        documents.sort(key=lambda item: item["upload_time"], reverse=True)
        return jsonify({"documents": documents})
    except Exception as exc:
        return jsonify({"error": f"Error getting documents: {exc}"}), 500


@bp.route("/api/documents/<filename>", methods=["DELETE"])
def delete_document(filename):
    dependency_error = _require_component(search_engine, "Search engine is unavailable")
    if dependency_error:
        return dependency_error

    try:
        filepath = os.path.join(current_app.config["UPLOAD_FOLDER"], filename)
        if not os.path.exists(filepath):
            return jsonify({"error": "Document not found"}), 404

        os.remove(filepath)
        search_engine.delete_document(filename)

        original_filename = filename.split("_", 1)[1] if "_" in filename else filename
        return jsonify({"success": True, "message": f"Document {original_filename} deleted successfully"})
    except Exception as exc:
        return jsonify({"error": f"Error deleting document: {exc}"}), 500
