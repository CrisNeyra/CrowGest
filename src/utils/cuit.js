const CUIT_MULTIPLIERS = [5, 4, 3, 2, 7, 6, 5, 4, 3, 2];

export function digitsOnly(value) {
  return String(value || '').replace(/\D/g, '');
}

export function isValidCuit(value) {
  const digits = digitsOnly(value);
  if (digits.length !== 11) return false;
  const total = digits
    .slice(0, 10)
    .split('')
    .reduce((acc, digit, index) => acc + Number(digit) * CUIT_MULTIPLIERS[index], 0);
  const resto = total % 11;
  let verificador = 11 - resto;
  if (verificador === 11) verificador = 0;
  if (verificador === 10) return false;
  return verificador === Number(digits[10]);
}

export function formatCuit(value) {
  const digits = digitsOnly(value);
  if (digits.length !== 11) return value || '';
  return `${digits.slice(0, 2)}-${digits.slice(2, 10)}-${digits.slice(10)}`;
}

export function normalizeCuit(value) {
  const digits = digitsOnly(value);
  return digits.length ? digits : '';
}
