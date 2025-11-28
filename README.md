# OpenAPI to PDF Converter

OpenAPI 3.0 YAML 스펙 문서를 보기 좋은 PDF 문서로 변환하는 Python 스크립트입니다.

## Features

- OpenAPI 3.0 YAML 파일을 PDF로 변환
- 한글 완벽 지원 (Windows, macOS, Linux)
- 태그별 API 엔드포인트 그룹핑
- HTTP 메서드별 색상 구분 (GET, POST, PUT, DELETE, PATCH)
- 파라미터, Request Body, Response 스키마 테이블 출력
- 목차(Table of Contents) 자동 생성

## Requirements

- Python 3.7+
- pyyaml
- reportlab

## Installation

### 1. 저장소 클론

```bash
git clone https://github.com/lfin-open/convert-openapi-to-pdf.git
cd convert_openapi_to_pdf
```

### 2. 가상환경 생성 및 활성화

```bash
python3 -m venv ~/myenv
source ~/myenv/bin/activate
pip install --upgrade pip
pip install pyyaml reportlab
```

Windows의 경우:
```powershell
python -m venv %USERPROFILE%\myenv
%USERPROFILE%\myenv\Scripts\activate
pip install --upgrade pip
pip install pyyaml reportlab
```

### 3. 한글 폰트 설치 (선택사항)

스크립트는 OS별 기본 한글 폰트를 자동으로 찾습니다. 한글이 깨지는 경우 아래 폰트를 설치하세요.

**Linux (Ubuntu/Debian):**
```bash
sudo apt install fonts-noto-cjk
```

**macOS:**
```bash
brew install font-nanum-gothic
```

**Windows:**
- 맑은 고딕이 기본 설치되어 있습니다.

## Usage

```bash
# 기본 사용법 (출력 파일명 자동 생성)
python convert_openapi_to_pdf_local.py <input.yaml>

# 출력 파일명 지정
python convert_openapi_to_pdf_local.py <input.yaml> <output.pdf>
```

### 예시

```bash
# YAML 파일을 같은 이름의 PDF로 변환
python convert_openapi_to_pdf_local.py api_spec.yaml
# 결과: api_spec.pdf

# 출력 파일명 직접 지정
python convert_openapi_to_pdf_local.py api_spec.yaml my_api_document.pdf
```

## Output

생성된 PDF에는 다음 내용이 포함됩니다:

1. **타이틀 페이지** - API 제목, 버전, 설명
2. **서버 목록** - 정의된 서버 URL
3. **목차** - 태그별 엔드포인트 개수
4. **API 엔드포인트** (태그별 그룹핑)
   - HTTP 메서드 및 경로
   - Summary / Description
   - Parameters 테이블
   - Request Body 스키마
   - Response 스키마
   - Security 요구사항
5. **Security Schemes** - 인증 방식 정의

## Supported Font Priority

| OS | 폰트 (우선순위) |
|---|---|
| Windows | 맑은 고딕 → 나눔고딕 → 굴림 |
| macOS | Apple SD Gothic Neo → 나눔고딕 → Apple Gothic |
| Linux | Noto Sans CJK KR → 나눔고딕 |

## License

MIT License
