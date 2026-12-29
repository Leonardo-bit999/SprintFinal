import { HttpErrorResponse } from '@angular/common/http';

/** Extrai uma mensagem amigável de um erro da API. */
export function errorMessage(error: unknown, fallback = 'Algo deu errado. Tente novamente.'): string {
  if (error instanceof HttpErrorResponse) {
    if (error.status === 0) {
      return 'Não consegui falar com o servidor. Ele pode estar acordando; tente de novo em instantes.';
    }
    const detail = error.error?.detail;
    if (typeof detail === 'string') return detail;
    if (Array.isArray(detail) && detail[0]?.msg) return String(detail[0].msg);
  }
  return fallback;
}

export const STATUS_LABEL: Record<string, string> = {
  pending: 'Aguardando análise',
  processing: 'Analisando',
  completed: 'Pronto',
  error: 'Falhou',
};
