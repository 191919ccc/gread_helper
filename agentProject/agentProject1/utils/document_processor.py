import os
from typing import List, Dict
from PyPDF2 import PdfReader
import docx2txt
import openpyxl
import pandas as pd


class DocumentProcessor:
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 100):
        """初始化文档处理器
        
        Args:
            chunk_size: 文本块的大小，默认为1000个字符
            chunk_overlap: 文本块之间的重叠大小，默认为100个字符
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def process_document(self, file_path: str) -> List[Dict[str, str]]:
        """处理文档并返回文本块
        
        Args:
            file_path: 文档的路径
            
        Returns:
            文本块的列表，每个文本块包含内容和元数据
        """
        try:
            # 获取文件扩展名
            _, ext = os.path.splitext(file_path)
            ext = ext.lower()

            # 根据文件类型选择相应的解析方法
            if ext == '.pdf':
                text = self._parse_pdf(file_path)
            elif ext == '.docx':
                text = self._parse_docx(file_path)
            elif ext == '.doc':
                text = self._parse_doc(file_path)
            elif ext == '.txt':
                text = self._parse_txt(file_path)
            elif ext in ['.xlsx', '.xls']:
                text = self._parse_excel(file_path)
            elif ext in ['.jpg', '.jpeg', '.png', '.gif', '.bmp']:
                text = self._parse_image(file_path)
            elif ext in ['.mp3', '.wav', '.ogg', '.flac', '.aac']:
                text = self._parse_audio(file_path)
            elif ext in ['.mp4', '.avi', '.mov', '.wmv', '.flv']:
                text = self._parse_video(file_path)
            else:
                raise ValueError(f"Unsupported file type: {ext}")

            # 将文本分割成块
            chunks = self._split_text(text)

            # 添加元数据
            chunks_with_metadata = []
            for i, chunk in enumerate(chunks):
                chunks_with_metadata.append({
                    "page_content": chunk,
                    "metadata": {
                        "source": os.path.basename(file_path),
                        "chunk_id": i,
                        "total_chunks": len(chunks)
                    }
                })

            return chunks_with_metadata

        except Exception as e:
            print(f"Error processing document {file_path}: {e}")
            raise

    def _parse_pdf(self, file_path: str) -> str:
        """解析PDF文件
        
        Args:
            file_path: PDF文件的路径
            
        Returns:
            提取的文本
        """
        text = ""
        with open(file_path, 'rb') as f:
            reader = PdfReader(f)
            for page in reader.pages:
                page_text = page.extract_text() or ""
                # 清洗文本：去除多余的空格，特别是中文字符间的空格
                page_text = self._clean_text(page_text)
                text += page_text
        return text

    def _parse_docx(self, file_path: str) -> str:
        """解析DOCX文件
        
        Args:
            file_path: DOCX文件的路径
            
        Returns:
            提取的文本
        """
        try:
            # 尝试使用docx2txt解析DOCX文件
            text = docx2txt.process(file_path)
            # 清洗文本
            return self._clean_text(text)
        except KeyError as e:
            # 处理DOCX格式不正确的情况
            if "word/document.xml" in str(e):
                print(f"Warning: DOCX文件 {file_path} 格式不正确，缺少必要的结构")
                # 尝试使用zipfile直接读取文件内容
                import zipfile
                import re
                try:
                    with zipfile.ZipFile(file_path, 'r') as zf:
                        # 列出所有文件
                        files = zf.namelist()
                        # 尝试读取所有xml文件
                        text = ""
                        for file in files:
                            if file.endswith('.xml'):
                                try:
                                    content = zf.read(file).decode('utf-8')
                                    # 使用正则表达式移除XML标签
                                    text += re.sub('<[^<]+?>', '', content) + '\n'
                                except Exception:
                                    continue
                        if text:
                            return self._clean_text(text)
                        else:
                            return "无法解析DOCX文件：文件格式不正确"
                except Exception as zip_e:
                    print(f"Error parsing DOCX with zipfile: {zip_e}")
                    return "无法解析DOCX文件：文件格式不正确"
            else:
                raise e
        except Exception as e:
            print(f"Error parsing DOCX file: {e}")
            return "无法解析DOCX文件：未知错误"

    def _parse_doc(self, file_path: str) -> str:
        """解析DOC文件
        
        Args:
            file_path: DOC文件的路径
            
        Returns:
            提取的文本
        """
        try:
            # 使用pywin32库（仅Windows平台）
            import win32com.client
            import pythoncom
            import os
            
            # 初始化COM库（在多线程环境中必须调用）
            pythoncom.CoInitialize()
            
            # 创建Word应用程序对象
            word = win32com.client.Dispatch("Word.Application")
            word.Visible = False
            
            # 打开文档
            doc = word.Documents.Open(os.path.abspath(file_path))
            
            # 提取文本
            text = doc.Content.Text
            
            # 关闭文档
            doc.Close()
            
            # 退出Word应用程序
            word.Quit()
            
            # 取消初始化COM库
            pythoncom.CoUninitialize()
            
            # 清洗文本
            return self._clean_text(text)
        except ImportError:
            print(f"Error: pywin32库未安装，无法解析DOC文件 {file_path}")
            return "无法解析DOC文件：缺少pywin32库"
        except Exception as e:
            print(f"Error parsing DOC file {file_path}: {e}")
            # 确保COM库被正确卸载
            try:
                import pythoncom
                pythoncom.CoUninitialize()
            except:
                pass
            return "无法从DOC文件中提取文本"

    def _parse_txt(self, file_path: str) -> str:
        """解析TXT文件
        
        Args:
            file_path: TXT文件的路径
            
        Returns:
            提取的文本
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            text = f.read()
            # 清洗文本
            return self._clean_text(text)

    def _parse_excel(self, file_path: str) -> str:
        """解析Excel文件
        
        Args:
            file_path: Excel文件的路径
            
        Returns:
            提取的文本
        """
        text = ""
        try:
            # 使用pandas读取Excel文件
            df = pd.read_excel(file_path)
            text = df.to_string(index=False)
        except Exception as e:
            print(f"Error parsing Excel with pandas: {e}")
            # 使用openpyxl作为备选方案
            wb = openpyxl.load_workbook(file_path)
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                text += f"\nSheet: {sheet_name}\n"
                for row in sheet.iter_rows(values_only=True):
                    row_text = "\t".join([str(cell) if cell is not None else "" for cell in row])
                    text += f"{row_text}\n"
        return text

    def _parse_image(self, file_path: str) -> str:
        """解析图像文件，使用OCR提取文本并使用多模态模型分析内容
        
        Args:
            file_path: 图像文件的路径
            
        Returns:
            提取的文本和图像分析结果
        """
        try:
            # 导入必要的库
            from PIL import Image
            from models.my_llm import multiModel_llm

            # 使用pytesseract进行OCR文本提取（如果可用）
            ocr_text = ""
            ocr_error = ""
            try:
                import pytesseract
                image = Image.open(file_path)
                ocr_text = pytesseract.image_to_string(image, lang='chi_sim+eng')
                ocr_text = self._clean_text(ocr_text)
            except (ImportError, Exception) as e:
                # 统一处理tesseract相关错误
                error_message = str(e)
                if "tesseract" in error_message.lower() or isinstance(e, ImportError):
                    ocr_error = "(OCR提取失败：tesseract未安装或不在系统PATH中。请安装tesseract并配置环境变量后重试。)"
                else:
                    ocr_error = f"(OCR提取失败：{str(e)})"

            # 使用multiModel_llm分析图像内容
            try:
                # 构建消息列表，描述图像内容
                if ocr_text:
                    messages = [
                        {"role": "system",
                         "content": "你是一位专业的图像分析专家，请详细描述图片的内容，包括场景、物体、颜色、布局等所有可见元素。"},
                        {"role": "user",
                         "content": f"请详细描述这张图片的内容：\n\n图片文件：{os.path.basename(file_path)}\nOCR提取的文本：{ocr_text}"}
                    ]
                else:
                    messages = [
                        {"role": "system",
                         "content": "你是一位专业的图像分析专家，请详细描述图片的内容，包括场景、物体、颜色、布局等所有可见元素。即使没有OCR文本，也要尽可能详细地描述图片内容。"},
                        {"role": "user",
                         "content": f"请详细描述这张图片的内容：\n\n图片文件：{os.path.basename(file_path)}\n注意：由于OCR提取失败，没有文本信息，请仅根据图像内容进行描述。"}
                    ]

                # 调用multiModel_llm生成图像分析
                image_analysis = multiModel_llm.invoke(messages)
                analysis_text = image_analysis.content
            except Exception as e:
                print(f"Error analyzing image with multiModel_llm: {e}")
                analysis_text = "无法分析图像内容"

            # 组合OCR文本和图像分析结果
            result_text = f"=== 图像文件：{os.path.basename(file_path)} ===\n"
            if ocr_text:
                result_text += f"OCR提取的文本：\n{ocr_text}\n\n"
            elif ocr_error:
                result_text += f"OCR状态：{ocr_error}\n\n"
            result_text += f"图像内容分析：\n{analysis_text}\n"

            return result_text
        except Exception as e:
            print(f"Error parsing image {file_path}: {e}")
            raise

    def _parse_audio(self, file_path: str) -> str:
        """解析音频文件，提取语音并使用多模态模型分析内容
        
        Args:
            file_path: 音频文件的路径
            
        Returns:
            提取的文本和音频分析结果
        """
        temp_wav_path = None

        try:
            # 导入必要的库
            import speech_recognition as sr
            from pydub import AudioSegment
            from models.my_llm import multiModel_llm
            import tempfile
            import os

            # 创建临时WAV文件，因为SpeechRecognition主要支持WAV格式
            with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as temp_wav:
                temp_wav_path = temp_wav.name

            # 将音频文件转换为WAV格式
            audio = AudioSegment.from_file(file_path)
            audio.export(temp_wav_path, format='wav')

            # 使用SpeechRecognition进行语音识别
            recognizer = sr.Recognizer()
            with sr.AudioFile(temp_wav_path) as source:
                audio_data = recognizer.record(source)

                # 尝试使用Google语音识别（免费但需要网络）
                try:
                    transcript = recognizer.recognize_google(audio_data, language='zh-CN')
                except sr.UnknownValueError:
                    transcript = "无法识别语音内容"
                except sr.RequestError:
                    # 如果Google语音识别失败，尝试使用其他识别器或返回错误
                    transcript = "语音识别服务不可用"

            transcript = self._clean_text(transcript)

            # 使用multiModel_llm分析音频内容
            try:
                # 构建消息列表，描述音频内容
                messages = [
                    {"role": "user",
                     "content": f"请分析这段音频的内容：\n\n音频文件：{os.path.basename(file_path)}\n语音识别文本：{transcript}"}
                ]

                # 调用multiModel_llm生成音频分析
                audio_analysis = multiModel_llm.invoke(messages)
                analysis_text = audio_analysis.content
            except Exception as e:
                print(f"Error analyzing audio with multiModel_llm: {e}")
                analysis_text = "无法分析音频内容"

            # 组合语音识别文本和音频分析结果
            result_text = f"=== 音频文件：{os.path.basename(file_path)} ===\n"
            result_text += f"语音识别文本：\n{transcript}\n\n"
            result_text += f"音频内容分析：\n{analysis_text}\n"

            return result_text
        except Exception as e:
            print(f"Error parsing audio {file_path}: {e}")
            raise
        finally:
            # 清理临时文件
            import os
            if temp_wav_path and os.path.exists(temp_wav_path):
                os.unlink(temp_wav_path)

    def evaluate_graduation_paper(self, file_path: str, original_filename: str = None) -> Dict[str, any]:
        """评估毕业论文或任务书并给出评分（60-100分）
        
        Args:
            file_path: 文档的路径
            original_filename: 原始文件名（可选）
            
        Returns:
            包含评分和评语的字典
        """
        try:
            # 导入必要的库
            from models.my_llm import multiModel_llm
            import os
            import re

            # 处理文档，获取文本内容
            chunks = self.process_document(file_path)
            full_text = "\n".join([chunk["page_content"] for chunk in chunks])
            
            # 检查文档内容是否有效
            if not full_text or len(full_text.strip()) < 10:
                print("Error: Document content is empty or too short. Cannot process.")
                return {
                    "error": "文档内容为空或太短，无法处理",
                    "comment": "文档内容为空或太短，无法进行评估。请确保上传的文件包含有效内容。"
                }

            # 优先按照文件名判断文档类型 - 增强版
            # 1. 确定要使用的文件名（优先使用原始文件名）
            # 检查是否传递了原始文件名
            if original_filename:
                # 使用传递的原始文件名
                filename_to_check = original_filename
                print(f"Using provided original filename: {filename_to_check}")
            else:
                # 如果没有传递原始文件名，则使用文件路径中的文件名
                filename_to_check = os.path.basename(file_path)
                print(f"Using filename from path: {filename_to_check}")
            
            # 2. 转换为小写用于匹配
            file_name_lower = filename_to_check.lower()
            print(f"Lowercase filename: {file_name_lower}")
            
            # 3. 初始化变量
            document_type = None
            prompt_file_path = None
            
            # 4. 直接检查"任务书"是否在原始文件名或小写文件名中
            task_book_found = "任务书" in filename_to_check or "任务书" in file_name_lower
            print(f"Task book keyword found in filename: {task_book_found}")
            
            # 5. 如果找到"任务书"关键词，直接判断为任务书
            if task_book_found:
                document_type = "任务书"
                prompt_file_path = "./提示词-任务书.txt"
                print(f"✓ DIRECT MATCH: Document type determined as {document_type} because filename contains '任务书'")
            else:
                # 6. 如果没有直接匹配，进行扩展关键词匹配
                print("No direct '任务书' match found, checking extended keywords...")
                
                # 文件名包含任务书关键词 - 增加更多常见格式
                task_book_file_keywords = ["任务书", "taskbook", "task_book", "毕业任务书", "设计任务书", "开题任务书"]
                # 文件名包含论文关键词
                paper_file_keywords = ["论文", "paper", "thesis", "dissertation", "毕业论文", "毕业设计论文"]
                
                print(f"Checking task book keywords: {task_book_file_keywords}")
                print(f"Checking paper keywords: {paper_file_keywords}")
                
                # 检查任务书关键词
                has_task_book_keyword = any(keyword in file_name_lower for keyword in task_book_file_keywords)
                print(f"Has task book keyword: {has_task_book_keyword}")
                
                # 检查论文关键词
                has_paper_keyword = any(keyword in file_name_lower for keyword in paper_file_keywords)
                print(f"Has paper keyword: {has_paper_keyword}")
                
                # 先从文件名判断
                if has_task_book_keyword:
                    document_type = "任务书"
                    prompt_file_path = "./提示词-任务书.txt"
                    print(f"✓ Document type determined by filename: {document_type}")
                elif has_paper_keyword:
                    document_type = "论文"
                    prompt_file_path = "./提示词-论文.txt"
                    print(f"✓ Document type determined by filename: {document_type}")
                else:
                    print("✗ No matching keywords found in filename")
            
            # 如果文件名无法明确判断，则使用内容关键词辅助判断
            if not document_type:
                print("Document type not determined by filename, using content analysis...")
                
                # 任务书关键词（设置权重，主要关键词权重更高）
                task_book_keywords = {
                    "毕业论文任务书": 5,  # 高权重关键词
                    "设计任务书": 5,      # 高权重关键词
                    "任务书": 4,          # 高权重关键词
                    "课题基本信息": 3,
                    "核心研究/设计内容": 3,
                    "任务具体要求": 3,
                    "进度安排": 3,
                    "预期成果/交付物": 3,
                    "研究背景与意义": 2,
                    "研究方法与技术路线": 2
                }
                
                # 论文关键词
                paper_keywords = {
                    "摘要": 4,
                    "abstract": 4,
                    "文献综述": 4,
                    "实验结果": 4,
                    "参考文献": 4,
                    "reference": 4,
                    "结论": 3,
                    "引言": 2,
                    "研究方法": 2,
                    "论文": 3
                }
                
                # 转换文本为小写进行关键词匹配
                text_lower = full_text.lower()
                
                # 统计任务书和论文关键词的权重得分
                task_book_score = sum(weight for keyword, weight in task_book_keywords.items() if keyword in text_lower)
                paper_score = sum(weight for keyword, weight in paper_keywords.items() if keyword in text_lower)
                
                # 判断文档类型：任务书得分大于等于论文得分时，优先判断为任务书
                if task_book_score >= paper_score:
                    document_type = "任务书"
                    prompt_file_path = "./提示词-任务书.txt"
                else:
                    document_type = "论文"
                    prompt_file_path = "./提示词-论文.txt"
            
            print(f"Document type detected: {document_type}")
            
            # 读取评分标准文件
            prompt_content = ""
            try:
                with open(prompt_file_path, 'r', encoding='utf-8') as f:
                    prompt_content = f.read()
            except FileNotFoundError:
                print(f"Warning: 评分标准文件 {prompt_file_path} 未找到")
            except Exception as e:
                print(f"Error reading prompt file: {e}")
            
            # 构建提示词，要求模型根据相应的评分标准进行评分
            messages = [
                {
                    "role": "system",
                    "content": f"""{prompt_content}\n\n根据上述评分标准，请对用户提供的{document_type}进行评分（60-100分），并给出评语。
请确保按照评分标准中的要求进行评估和输出。"""
                },
                {
                    "role": "user",
                    "content": f"请评审以下{document_type}：\n\n文件名称：{os.path.basename(file_path)}\n文件内容：{full_text[:10000]}...（完整内容已提供）\n\n请根据提供的评分标准进行评估，给出详细的评分和评语。"
                }
            ]

            # 调用multiModel_llm生成评分
            response = multiModel_llm.invoke(messages)
            response_text = response.content

            # 解析模型输出
            import json
            import re
            
            try:
                # 尝试从响应中提取JSON格式的评分结果
                # 改进的正则表达式，更准确地匹配JSON格式
                # 匹配可能包含换行符的JSON对象
                # 先尝试匹配最外层的JSON对象
                json_match = re.search(r'\{[\s\S]*\}', response_text)
                
                # 如果没有找到，尝试匹配更简单的JSON对象格式
                if not json_match:
                    # 匹配简单的键值对JSON对象
                    json_pattern = r'\{[^}]*\}'
                    json_match = re.search(json_pattern, response_text, re.DOTALL)
                
                if json_match:
                    json_str = json_match.group()
                    try:
                        evaluation = json.loads(json_str)
                        
                        # 如果模型返回了category_scores，计算各部分得分之和并作为总分
                        # 这样可以确保逐项批阅结果和综合评分的总分数一致
                        if evaluation.get("category_scores"):
                            # 确保所有得分都是数字类型，并且将浮点数四舍五入为整数
                            # 这样可以确保前端和后端的总分计算方式一致
                            cleaned_scores = {}
                            for category, score in evaluation["category_scores"].items():
                                try:
                                    # 清理分类名称（去除前后空格和特殊字符）
                                    clean_category = category.strip()
                                    if not clean_category:
                                        continue  # 跳过空的分类名称
                                    
                                    # 尝试将得分转换为数字并四舍五入为整数
                                    cleaned_score = float(score)
                                    cleaned_score = int(round(cleaned_score))
                                    
                                    # 确保分数在合理范围内（0-100）
                                    cleaned_score = max(0, min(100, cleaned_score))
                                    
                                    cleaned_scores[clean_category] = cleaned_score
                                except (ValueError, TypeError):
                                    print(f"Warning: Invalid score '{score}' for category '{category}', skipping this entry")
                                    continue  # 跳过无效的条目
                            
                            # 检查清理后的scores是否为空
                            if cleaned_scores:
                                # 更新category_scores为清理后的版本
                                evaluation["category_scores"] = cleaned_scores
                                
                                # 计算总分 - 不再直接相加，而是使用模型返回的总分或重新计算
                                # 这样可以避免总分总是接近100分的问题
                                calculated_score = 0
                                
                                # 如果模型返回了score字段，优先使用模型返回的总分
                                if "score" in evaluation:
                                    try:
                                        calculated_score = float(evaluation["score"])
                                        calculated_score = round(calculated_score)
                                        calculated_score = max(0, min(100, calculated_score))
                                    except (ValueError, TypeError):
                                        print(f"Warning: Model returned invalid score '{evaluation['score']}', recalculating.")
                                        calculated_score = 0
                                
                                # 如果没有模型返回的score或score无效，重新计算总分
                                if calculated_score == 0:
                                    # 根据分类名称设置对应的权重（满分）
                                    total_max_score = 0
                                    total_score = 0
                                    
                                    for category, score in cleaned_scores.items():
                                        # 设置每个分类的满分
                                        max_score = 10  # 默认满分10分
                                        if "学术价值" in category:
                                            max_score = 30
                                        elif "理论基础" in category:
                                            max_score = 25
                                        elif "研究方法" in category:
                                            max_score = 20
                                        elif "研究结果" in category:
                                            max_score = 15
                                        elif "论文结构" in category:
                                            max_score = 10
                                        # 任务书评分标准
                                        elif "课题基本信息" in category:
                                            max_score = 10
                                        elif "研究背景" in category:
                                            max_score = 15
                                        elif "核心研究" in category:
                                            max_score = 25
                                        elif "技术路线" in category:
                                            max_score = 15
                                        elif "任务具体要求" in category:
                                            max_score = 15
                                        elif "进度安排" in category:
                                            max_score = 10
                                        elif "预期成果" in category:
                                            max_score = 10
                                        
                                        total_max_score += max_score
                                        total_score += score
                                    
                                    # 计算总分百分比
                                    if total_max_score > 0:
                                        calculated_score = round((total_score / total_max_score) * 100)
                                    else:
                                        calculated_score = round(sum(cleaned_scores.values()) / len(cleaned_scores)) if cleaned_scores else 0
                                    
                                    # 确保总分在合理范围内（0-100）
                                    calculated_score = max(0, min(100, calculated_score))
                                
                                # 使用计算的总分
                                evaluation["score"] = calculated_score
                                print(f"Total score set to: {calculated_score}")
                                print(f"Category scores: {cleaned_scores}")
                            else:
                                # 如果cleaned_scores为空，移除category_scores字段
                                print("Warning: category_scores is empty after cleaning, removing field")
                                del evaluation["category_scores"]
                        
                        return evaluation
                    except json.JSONDecodeError as e:
                        print(f"Error: Failed to parse JSON: {e}")
                        print(f"JSON string: {json_str[:100]}...")  # 只打印前100个字符
                        # JSON解析失败，继续执行后续代码
                else:
                    print("Error: Unable to find JSON pattern in response from multiModel_llm")
                    print(f"Response text (first 200 chars): {response_text[:200]}...")
                    
                # 如果没有JSON格式或JSON解析失败，返回原始响应并做安全归一化
                result = {"comment": response_text}
                return self._normalize_evaluation_result(result, response_text)
            except Exception as e:
                print(f"Error parsing evaluation result: {e}")
                # 解析失败时返回原始响应并做安全归一化
                result = {"comment": response_text}
                return self._normalize_evaluation_result(result, response_text)
        except Exception as e:
            print(f"Error evaluating {document_type} {file_path}: {e}")
            # 处理失败时返回错误信息
            return {
                "comment": f"无法评估{document_type}：{str(e)}"
            }

    def _normalize_evaluation_result(self, result: Dict[str, any], response_text: str) -> Dict[str, any]:
        """归一化回退评分结果，避免从正文误提取大量数字造成异常高分。"""
        import re

        normalized = dict(result) if isinstance(result, dict) else {}
        comment = normalized.get("comment") or response_text or ""
        normalized["comment"] = comment

        score = None
        raw_score = normalized.get("score")
        if isinstance(raw_score, (int, float)):
            score = int(round(raw_score))
        elif isinstance(raw_score, str) and raw_score.strip().isdigit():
            score = int(raw_score.strip())
        else:
            matched = re.search(r"(?:总分|总分为|最终得分|综合评分|评分)\s*[:：]?\s*([0-9]{1,3})", comment, re.IGNORECASE)
            if matched:
                score = int(matched.group(1))

        if score is None:
            score = 60
        normalized["score"] = max(0, min(100, score))

        category_scores = normalized.get("category_scores")
        if isinstance(category_scores, dict):
            cleaned_scores = {}
            for key, value in category_scores.items():
                key_str = str(key).strip() if key is not None else ""
                if not key_str:
                    continue
                try:
                    num = int(round(float(value)))
                except Exception:
                    continue
                if 0 <= num <= 100:
                    cleaned_scores[key_str] = num
            if cleaned_scores:
                normalized["category_scores"] = cleaned_scores
            else:
                normalized.pop("category_scores", None)

        return normalized

    def _parse_video(self, file_path: str) -> str:
        """解析视频文件，提取音频和关键帧并使用多模态模型分析内容
        
        Args:
            file_path: 视频文件的路径
            
        Returns:
            提取的文本和视频分析结果
        """
        try:
            # 导入必要的库
            import cv2
            from models.my_llm import multiModel_llm
            import tempfile
            import os

            # 临时文件目录
            temp_dir = tempfile.mkdtemp()

            try:
                # 提取视频的关键帧
                video = cv2.VideoCapture(file_path)
                fps = video.get(cv2.CAP_PROP_FPS)
                frame_count = int(video.get(cv2.CAP_PROP_FRAME_COUNT))
                duration = frame_count / fps if fps > 0 else 0

                # 每秒提取一帧
                frames_to_extract = int(duration)
                if frames_to_extract == 0:
                    frames_to_extract = 1  # 至少提取一帧

                key_frames = []

                for i in range(min(frames_to_extract, 10)):  # 最多提取10帧
                    frame_time = i * (duration / frames_to_extract)  # 均匀分布帧
                    frame_pos = int(frame_time * fps)
                    video.set(cv2.CAP_PROP_POS_FRAMES, frame_pos)
                    success, frame = video.read()

                    if success:
                        frame_path = os.path.join(temp_dir, f'frame_{i}.jpg')
                        cv2.imwrite(frame_path, frame)
                        key_frames.append(frame_path)

                video.release()

                # 使用现有的图像处理逻辑处理关键帧
                frame_texts = []
                for frame_path in key_frames:
                    frame_text = self._parse_image(frame_path)
                    frame_texts.append(frame_text)

                # 尝试从视频中提取音频
                audio_text = ""
                audio_error = ""
                try:
                    import ffmpeg

                    # 从视频中提取音频
                    audio_output_path = os.path.join(temp_dir, 'audio.wav')
                    ffmpeg.input(file_path).output(audio_output_path, acodec='pcm_s16le', ac=1, ar='16k').run(
                        overwrite_output=True)

                    # 使用现有的音频处理逻辑处理提取的音频
                    audio_text = self._parse_audio(audio_output_path)
                except ImportError:
                    audio_error = "(无法提取音频：未安装ffmpeg库)"
                except Exception as e:
                    audio_error = f"(无法提取音频：{str(e)})"

                # 组合所有分析结果
                result_text = f"=== 视频文件：{os.path.basename(file_path)} ===\n"
                result_text += f"视频时长：{duration:.2f}秒\n"
                result_text += f"提取的关键帧数量：{len(key_frames)}\n"
                if audio_error:
                    result_text += f"音频状态：{audio_error}\n"
                result_text += "\n"

                # 添加音频分析结果（如果有）
                if audio_text:
                    result_text += "=== 音频分析 ===\n"
                    result_text += audio_text
                    result_text += "\n\n"

                # 添加关键帧分析结果
                for i, frame_text in enumerate(frame_texts[:3]):  # 只显示前3帧的分析结果
                    result_text += f"=== 关键帧 {i + 1}/{len(frame_texts)} 分析 ===\n"
                    result_text += frame_text
                    result_text += "\n\n"

                if len(frame_texts) > 3:
                    result_text += f"... 还有 {len(frame_texts) - 3} 帧的分析结果省略 ...\n\n"

                # 使用multiModel_llm对整个视频进行综合分析
                try:
                    # 构建视频内容摘要
                    frame_summaries = ""
                    if frame_texts:
                        # 提取前3个关键帧的分析结果
                        for i, frame_text in enumerate(frame_texts[:3]):
                            # 更安全地提取分析内容
                            frame_analysis = ""
                            if "图像内容分析：" in frame_text:
                                try:
                                    frame_analysis = frame_text.split("图像内容分析：")[1].strip()
                                    # 如果分析结果太短或包含错误信息，使用完整的frame_text
                                    if len(frame_analysis) < 10 or "无法分析" in frame_analysis:
                                        frame_analysis = frame_text
                                except Exception:
                                    frame_analysis = frame_text
                            else:
                                frame_analysis = frame_text

                            frame_summaries += f"关键帧{i + 1}分析：{frame_analysis[:200]}...\n\n"  # 限制长度

                    # 提取音频转录内容
                    audio_summary = ""
                    if audio_text:
                        try:
                            if "语音识别文本：" in audio_text:
                                audio_summary = audio_text.split("语音识别文本：")[1].split("\n\n")[0].strip()
                            else:
                                # 如果没有语音识别文本，使用完整的audio_text
                                audio_summary = audio_text
                        except Exception:
                            audio_summary = audio_text

                    # 构建消息列表，包含视频的具体内容信息
                    content = f"请综合分析这个视频的内容：\n\n"
                    content += f"视频文件：{os.path.basename(file_path)}\n"
                    content += f"视频时长：{duration:.2f}秒\n"
                    content += f"音频状态：{audio_error if audio_error else '已提取'}\n"
                    content += f"关键帧数量：{len(key_frames)}\n"
                    content += f"关键帧分析数量：{len(frame_texts)}\n\n"

                    # 添加音频内容（如果有）
                    if audio_summary:
                        content += f"音频内容：\n{audio_summary[:300]}...\n\n"  # 限制长度
                    elif audio_error:
                        content += f"音频提取错误：{audio_error}\n\n"
                    else:
                        content += "未提取到音频内容\n\n"

                    # 添加关键帧内容（如果有）
                    if frame_summaries:
                        content += f"关键帧分析：\n{frame_summaries}\n"  # 已经限制了长度
                    else:
                        content += f"关键帧分析数量：{len(key_frames)}\n未获取到关键帧分析内容\n\n"

                    # 要求模型即使信息有限也要进行分析
                    content += "请根据以上所有信息对视频内容进行综合分析，包括：\n"
                    content += "1. 可能的场景类型（如教育、娱乐、演示等）\n"
                    content += "2. 可能的主题或内容方向\n"
                    content += "3. 基于视频时长和关键帧数量的内容丰富度评估\n"
                    content += "4. 对视频质量的初步评价\n"
                    content += "5. 改进建议\n"
                    content += "即使信息有限，也请给出详细、结构化的分析和合理的推测，不要只是说'信息有限'。"

                    messages = [
                        {"role": "user", "content": content}
                    ]

                    # 调用multiModel_llm生成视频综合分析
                    video_analysis = multiModel_llm.invoke(messages)
                    analysis_text = video_analysis.content

                    result_text += "=== 视频综合分析 ===\n"
                    result_text += analysis_text
                    result_text += "\n"
                except Exception as e:
                    print(f"Error analyzing video with multiModel_llm: {e}")
                    result_text += "=== 视频综合分析 ===\n"
                    result_text += "无法分析视频内容\n"

                return result_text
            finally:
                # 清理临时文件和目录
                import shutil
                shutil.rmtree(temp_dir)

        except Exception as e:
            # 提供更友好的错误信息
            error_msg = f"视频处理失败: {str(e)}"
            print(f"Error parsing video {file_path}: {e}")

            # 返回基本的视频信息，即使处理失败
            result_text = f"=== 视频文件：{os.path.basename(file_path)} ===\n"
            result_text += f"文件路径：{file_path}\n"
            result_text += f"处理状态：失败\n"
            result_text += f"错误信息：{error_msg}\n"

            return result_text

    def _convert_vertical_to_horizontal(self, text: str) -> str:
        """将竖排文本转换为横排文本
        
        Args:
            text: 竖排文本
            
        Returns:
            横排文本
        """
        lines = text.split('\n')
        horizontal_lines = []
        current_line = ''
        paragraph_length = 0
        max_paragraph_length = 50  # 段落最大长度，超过则换行

        for line in lines:
            stripped_line = line.strip()
            if stripped_line:
                # 合并短行成句子
                current_line += stripped_line
                paragraph_length += len(stripped_line)

                # 达到最大段落长度或遇到标点符号则换行
                if paragraph_length >= max_paragraph_length or stripped_line in ['.', '!', '?', '。', '！', '？', ';',
                                                                                 '；']:
                    horizontal_lines.append(current_line)
                    current_line = ''
                    paragraph_length = 0
            else:
                # 空行表示段落结束
                if current_line:
                    horizontal_lines.append(current_line)
                    current_line = ''
                    paragraph_length = 0

        if current_line:
            horizontal_lines.append(current_line)

        return '\n'.join(horizontal_lines)

    def _clean_text(self, text: str) -> str:
        """清洗文本，去除多余的空格和特殊字符，同时保留合理的段落结构
        
        Args:
            text: 要清洗的文本
            
        Returns:
            清洗后的文本
        """
        import re

        # 1. 首先处理每个汉字都换行的情况
        # 检测是否每个非空行只有一个字符
        lines = text.split('\n')
        single_char_lines = 0
        total_lines = 0

        for line in lines[:100]:  # 检查前100行
            stripped_line = line.strip()
            if stripped_line:
                total_lines += 1
                if len(stripped_line) == 1:
                    single_char_lines += 1

        # 如果大部分非空行都是单个字符，说明可能是每个字都换行的情况
        if total_lines > 0 and single_char_lines / total_lines > 0.7:
            # 直接合并所有非空行
            merged_text = ''.join([line.strip() for line in lines if line.strip()])
            # 重新分割为适当长度的行，并确保每行都有换行符
            lines = [merged_text[i:i + 50] for i in range(0, len(merged_text), 50)]
            # 使用单个换行符连接，保留适当的段落结构
            lines = lines  # 保持列表结构以便后续处理
        else:
            # 2. 检测并处理竖排文本
            # 竖排文本通常每行只有一个字符，且包含中文
            # 检查是否为竖排文本：
            short_line_count = 0  # 短行（≤3个字符）数量
            chinese_line_count = 0  # 包含中文字符的行数量
            total_valid_lines = 0  # 非空行总数

            for line in lines[:100]:  # 检查前100行
                stripped_line = line.strip()
                if stripped_line:
                    total_valid_lines += 1

                    # 统计短行
                    if len(stripped_line) <= 3:
                        short_line_count += 1

                    # 统计包含中文字符的行
                    if re.search(r'[\u4e00-\u9fa5]', stripped_line):
                        chinese_line_count += 1

            # 竖排文本判断条件：
            # - 至少有10行有效内容
            # - 短行比例超过60%
            # - 中文行比例超过50%
            is_vertical_text = (total_valid_lines > 10) and \
                               (short_line_count / total_valid_lines > 0.6) and \
                               (chinese_line_count / total_valid_lines > 0.5)

            if is_vertical_text:
                # 转换为横排文本
                text = self._convert_vertical_to_horizontal(text)
                # 重新分割行
                lines = text.split('\n')

        # 3. 处理所有行
        processed_lines = []
        current_paragraph = ""

        for line in lines:
            # 去除行首行尾的空格
            line = line.strip()

            if line:
                # 3. 去除中文字符间的空格（包括标点符号周围的空格）
                line = re.sub(r'(?<=[\u4e00-\u9fa5])\s+(?=[\u4e00-\u9fa5])', '', line)
                line = re.sub(r'(?<=[\u4e00-\u9fa5])\s+([，。！？、；：])', r'\1', line)
                line = re.sub(r'([，。！？、；：])\s+(?=[\u4e00-\u9fa5])', r'\1', line)

                # 4. 去除行内多余空格（保留单个空格）
                line = re.sub(r'\s+', ' ', line)

                # 合并行形成段落，保持适当的换行
                if current_paragraph and len(current_paragraph) > 50 and any(
                        p in line for p in ['.', '!', '?', '。', '！', '？']):
                    # 如果当前段落超过50字符且新行以标点开头，开始新段落
                    processed_lines.append(current_paragraph)
                    current_paragraph = line
                else:
                    current_paragraph += line
            else:
                # 空行表示段落结束
                if current_paragraph:
                    processed_lines.append(current_paragraph)
                    current_paragraph = ""

        # 添加最后一个段落
        if current_paragraph:
            processed_lines.append(current_paragraph)

        # 5. 合并所有段落，使用两个换行符分隔
        text = '\n\n'.join(processed_lines)

        # 6. 确保段落之间只有两个换行符
        text = re.sub(r'\n{3,}', '\n\n', text)

        # 7. 去除句子结尾多余的空格
        text = re.sub(r'\s+([。！？!?.])', r'\1', text)

        return text

    def _split_text(self, text: str) -> List[str]:
        """将文本分割成块，确保分割后的文本块格式整洁
        
        Args:
            text: 要分割的文本
            
        Returns:
            文本块的列表
        """
        chunks = []
        start = 0

        while start < len(text):
            end = start + self.chunk_size
            # 如果不是最后一个块，尝试在句子边界处分割
            if end < len(text):
                # 找到最近的句子结束符或段落结束
                for i in range(end, max(end - 200, start), -1):
                    if text[i] in ['.', '!', '?', '。', '！', '？', '\n\n']:
                        end = i + 1
                        break

            # 添加文本块
            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # 更新起始位置，考虑重叠
            start = end - self.chunk_overlap

        return chunks
