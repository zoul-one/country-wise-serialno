from barcode import Code128
from barcode.writer import SVGWriter


def serial_no_barcode(serial_no):
	"""Return an inline Code 128 SVG for a serial number, for use in print formats."""
	options = {"module_height": 9, "module_width": 0.25, "quiet_zone": 2.5, "write_text": False}
	svg = Code128(serial_no, writer=SVGWriter()).render(options).decode()
	return svg[svg.index("<svg") :]
