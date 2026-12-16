# Termo de Conferência de Materiais

Anexe as fotos do comprovante e dos itens e gere o PDF executivo (capa, resumo com ☑, fotos e anexos).

## Como funciona
1. Anexa a foto do comprovante de cada requisição: o app endireita a imagem e lê número, unidade, itens, quantidades e preços (OCR).
2. Você confere os dados, informa o **recebido** (já vem igual ao pedido), anexa as fotos de cada item e escreve observações se quiser.
3. O PDF é gerado e salvo na pasta Download do celular.

Divergências (a mais ou a menos) são marcadas automaticamente. O app avisa se a soma dos itens não bate com o total do comprovante.

## Instalação (Termux)
    bash instalar_termux.sh
    python app.py
Abra http://127.0.0.1:5000 no navegador do celular.

## Limites
- A quantidade recebida não é contada pelas fotos: você informa.
- O OCR pode errar acentos ou números; sempre confira a tela 2.
- Com o pacote de português do tesseract instalado, a leitura melhora.

Fonte Carlito (licença OFL) incluída em `fonts/`.
