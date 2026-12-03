from __future__ import annotations

from typing import TYPE_CHECKING, List, Literal, Union

from typing_extensions import Required, TypedDict

if TYPE_CHECKING:
    from .image_block_param import ImageBlockParam
    from .text_block_param import TextBlockParam

__all__ = ["UserMessageEventParams"]


class UserMessageEventParams(TypedDict, total=False):
    """User input accepts a non-empty array of text or image blocks."""

    content: Required[List[Union[TextBlockParam, ImageBlockParam]]]
    type: Required[Literal["user.message"]]
