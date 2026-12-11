import { apiGet } from './httpClient';

export function fetchSmtpStatus() {
  return apiGet('/api/v1/utilitarios/smtp-status');
}
