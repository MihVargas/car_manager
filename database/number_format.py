def format_integer(value):
    return f"{int(value):,}".replace(",", ".")


def parse_integer(value):
    normalized = str(value).strip().replace(".", "")
    if not normalized or not normalized.isdigit():
        raise ValueError("Informe um número inteiro válido")
    return int(normalized)


def format_decimal(value, decimals=2):
    formatted = f"{float(value):,.{decimals}f}"
    return formatted.replace(",", "X").replace(".", ",").replace("X", ".")


def parse_decimal(value):
    normalized = str(value).strip().replace("R$", "").replace(" ", "")
    if "," in normalized:
        normalized = normalized.replace(".", "").replace(",", ".")
    if not normalized:
        raise ValueError("Informe um número válido")
    try:
        return float(normalized)
    except ValueError as error:
        raise ValueError("Informe um número válido") from error
