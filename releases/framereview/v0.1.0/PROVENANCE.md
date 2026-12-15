Kudo, M., Toyama, J., & Shimbo, M. (1999), [Japanese Vowels](https://doi.org/10.24432/C5NS47), UCI Machine Learning Repository, CC BY 4.0. Genuine anonymous historical acoustic coefficients; published speaker groups used only for split isolation. Original utility and weights MIT. Example input uses one published vector sequence, without its group identifier.

    curl -fL 'https://archive.ics.uci.edu/static/public/128/japanese+vowels.zip' -o source.zip
    python framereview.py train source.zip replay
    diff -r verified-run replay

Source SHA-256 e5e4490ac4f18f12bff838ac9272367d192744c549dc0b69a55b6d5c640ab25f.
