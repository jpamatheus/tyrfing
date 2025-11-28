# Ferramentas para assinatura de PDFs e criação de certificado interno (autoassinado)
import os
from datetime import datetime, timezone, timedelta
from typing import Optional, Tuple

from endesive.pdf import cms

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from reportlab.lib.units import mm
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.lib.pagesizes import A4

from pypdf import PdfReader, PdfWriter

def ensure_internal_ca(ca_dir: str) -> Tuple[str, str]:
    """
    Garante a existência da CA interna (chave e certificado).
    Retorna (ca_key_path, ca_cert_path).
    """
    os.makedirs(ca_dir, exist_ok=True)
    ca_key_path = os.path.join(ca_dir, "ca_key.pem")
    ca_cert_path = os.path.join(ca_dir, "ca_cert.pem")

    if os.path.exists(ca_key_path) and os.path.exists(ca_cert_path):
        return ca_key_path, ca_cert_path

    # Gera chave e certificado raiz (CA)
    ca_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "PA"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Belém"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Huargos CA Interna"),
        x509.NameAttribute(NameOID.COMMON_NAME, "Huargos CA"),
    ])
    now = datetime.utcnow()
    cert_builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(ca_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now.replace(year=now.year + 10))
        .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=True,
                crl_sign=True,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
    )
    ca_cert = cert_builder.sign(ca_key, hashes.SHA256())

    # Salva chave e cert
    with open(ca_key_path, 'wb') as f:
        f.write(ca_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.TraditionalOpenSSL,
            encryption_algorithm=serialization.NoEncryption(),
        ))
    with open(ca_cert_path, 'wb') as f:
        f.write(ca_cert.public_bytes(serialization.Encoding.PEM))

    return ca_key_path, ca_cert_path

def issue_user_certificate_pfx(ca_key_path: str, ca_cert_path: str, common_name: str,
                               pfx_path: str, pfx_password: str,
                               organization: str = "Huargos", validity_years: int = 3):
    """
    Emite um certificado de usuário assinado pela CA interna e salva como .pfx (PKCS#12).
    """
    # Carrega CA
    with open(ca_key_path, 'rb') as f:
        ca_key = serialization.load_pem_private_key(f.read(), password=None)
    with open(ca_cert_path, 'rb') as f:
        ca_cert = x509.load_pem_x509_certificate(f.read())

    # Gera chave do usuário
    user_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "BR"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "PA"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "Belém"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, organization),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])
    now = datetime.utcnow()
    user_cert_builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(ca_cert.subject)
        .public_key(user_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now.replace(year=now.year + validity_years))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,  # nonRepudiation
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
    )
    user_cert = user_cert_builder.sign(ca_key, hashes.SHA256())

    pkcs12_bytes = pkcs12.serialize_key_and_certificates(
        name=common_name.encode('utf-8'),
        key=user_key,
        cert=user_cert,
        cas=[ca_cert],
        encryption_algorithm=serialization.BestAvailableEncryption(pfx_password.encode('utf-8')),
    )

    os.makedirs(os.path.dirname(pfx_path), exist_ok=True)
    with open(pfx_path, 'wb') as f:
        f.write(pkcs12_bytes)

    return pfx_path

def overlay_image_on_pdf(input_pdf_path: str, output_pdf_path: str,
                         image_path: str, x: float, y: float,
                         width: float, height: float, page_index: int = 0):
    """
    Sobrepõe uma imagem no PDF em (x,y) com tamanho width x height na página page_index.
    """
    # Cria um PDF de overlay com a imagem nas coordenadas desejadas
    overlay_pdf_path = output_pdf_path + ".overlay_tmp.pdf"
    c = rl_canvas.Canvas(overlay_pdf_path, pagesize=A4)
    c.drawImage(image_path, x, y, width=width, height=height, preserveAspectRatio=True, mask='auto')
    c.showPage()
    c.save()

    # Mescla overlay com a página alvo
    reader_input = PdfReader(input_pdf_path)
    reader_overlay = PdfReader(overlay_pdf_path)
    writer = PdfWriter()

    for i in range(len(reader_input.pages)):
        page = reader_input.pages[i]
        if i == page_index:
            page.merge_page(reader_overlay.pages[0])
        writer.add_page(page)

    with open(output_pdf_path, 'wb') as f:
        writer.write(f)

    # Remove temporário
    try:
        os.remove(overlay_pdf_path)
    except Exception:
        pass

def sign_pdf_a1(input_pdf_path: str, output_pdf_path: str, pfx_path: str, pfx_password: str,
                contact: str = "", location: str = "Belém/PA", reason: str = "Assinatura digital",
                signaturebox: Optional[Tuple[float, float, float, float]] = None,
                signaturepage: int = 0):
    """
    Assina o PDF com certificado A1 (.pfx). Se signaturebox for fornecida, cria assinatura visível.
    """
    with open(input_pdf_path, 'rb') as f:
        pdf_bytes = f.read()
    with open(pfx_path, 'rb') as f:
        pfx_bytes = f.read()

    tz = timezone(timedelta(hours=-3))
    signingdate = datetime.now(tz).strftime("%Y%m%d%H%M%S-03'00'")

    dct = {
        'sigflags': 3,
        'contact': contact,
        'location': location,
        'signingdate': signingdate,
        'reason': reason,
    }
    if signaturebox is not None:
        dct['signaturebox'] = signaturebox
        dct['signaturepage'] = signaturepage

    signed_pdf = cms.sign(pdf_bytes, dct, pfx_bytes, pfx_password)
    with open(output_pdf_path, 'wb') as f:
        f.write(signed_pdf)

def get_sector_symbol_path(base_dir: str, sector: str) -> str:
    """
    Retorna o caminho da imagem do símbolo do setor, com fallback para Huargos.png.
    """
    images_dir = os.path.join(base_dir, "assets", "images")
    mapping = {
        "Jurídico": "Juricico.png",  # nome do arquivo conforme o diretório
        "Huargos": "Huargos.png",
        "Edax": "Edax.png",
        "Ordo Draconum": "Ordo Draconum.png",
        "Zerotes": "Zerotes.png",
        # Adicione mais mapeamentos conforme necessário
    }
    filename = mapping.get(sector, "Huargos.png")
    path = os.path.join(images_dir, filename)
    return path if os.path.exists(path) else os.path.join(images_dir, "Huargos.png")

def generate_self_signed_pfx(common_name: str, pfx_path: str, pfx_password: str,
                             country: str = "BR", state: str = "PA", locality: str = "Belém",
                             organization: str = "Huargos", validity_years: int = 3):
    # Gera chave privada RSA
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    # Subject e Issuer iguais (autoassinado)
    subject = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, country),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, state),
        x509.NameAttribute(NameOID.LOCALITY_NAME, locality),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, organization),
        x509.NameAttribute(NameOID.COMMON_NAME, common_name),
    ])

    now = datetime.utcnow()
    cert_builder = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(private_key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now)
        .not_valid_after(now.replace(year=now.year + validity_years))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=True,  # nonRepudiation
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
    )

    certificate = cert_builder.sign(private_key, hashes.SHA256())

    pkcs12_bytes = pkcs12.serialize_key_and_certificates(
        name=common_name.encode('utf-8'),
        key=private_key,
        cert=certificate,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(pfx_password.encode('utf-8')),
    )

    os.makedirs(os.path.dirname(pfx_path), exist_ok=True)
    with open(pfx_path, 'wb') as f:
        f.write(pkcs12_bytes)

    return pfx_path