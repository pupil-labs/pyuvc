import pytest
from uvc.uvc_bindings import Frame, MJPEGFrame


@pytest.mark.parametrize("frame_type", [Frame, MJPEGFrame])
def test_pts_is_optional_and_read_only(frame_type):
    frame = frame_type()
    assert frame.pts is None
    with pytest.raises(AttributeError):
        frame.pts = 0
