Return `pass` and an empty issues array if no defect is established or
suspected. Otherwise return `fail` for an established defect or `uncertain`
for a possible defect. Give at most two material findings. Quote the
shortest exact original and revised wording (use an empty string for
an absent span), explain the discrepancy, indicate certainty, and say
whether repair is possible.
