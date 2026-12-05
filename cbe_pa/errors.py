"""사용자에게 안내창으로 보여 줄 오류."""


class AppError(Exception):
    """안내창 제목(title)과 본문(str(e))을 가진 오류."""

    def __init__(self, title: str, message: str):
        super().__init__(message)
        self.title = title


# 여러 모듈이 함께 쓰는 문구
HWP_FORMAT_MESSAGE = "한글 5.0 이상 형식(hwp, hwpx)의 인사발령서만 읽을 수 있습니다."
HWP_DRM_MESSAGE = ("문서 보안(DRM)이 적용된 한글 문서는 읽을 수 없습니다.\n"
                   "보안을 해제하거나 한글에서 일반 문서로 저장한 뒤 다시 넣어 주세요.")
HWP_NOT_DOCUMENT_MESSAGE = (HWP_FORMAT_MESSAGE + "\n"
                            "한글에서 열리는 파일이라면 문서 보안(DRM)이 적용되어 있을 수 있습니다. "
                            "보안을 해제하거나 한글에서 일반 문서로 저장한 뒤 다시 넣어 주세요.")
HWP_PASSWORD_MESSAGE = "암호가 걸린 한글 문서는 읽을 수 없습니다.\n한글에서 암호를 해제하고 다시 저장한 뒤 넣어 주세요."
HWP_BROKEN_MESSAGE ="한글 파일을 읽지 못했습니다. 파일이 손상되었을 수 있습니다.\n한글에서 열어 다시 저장한 뒤 넣어 주세요."
