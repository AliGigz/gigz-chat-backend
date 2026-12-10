from io import BytesIO
from PIL import Image
from django.core.files.base import ContentFile


def resize_image(image, size=(1024, 1024)):
    img = Image.open(image)
    img.thumbnail(size)

    output = BytesIO()

    image_format = img.format or 'JPEG'

    if image_format.upper() == 'JPEG':
        img = img.convert('RGB')

    img.save(output, format=image_format)

    output.seek(0)

    return ContentFile(output.read(), name=image.name)
