import { HttpErrorResponse, HttpInterceptorFn } from '@angular/common/http';
import { inject } from '@angular/core';
import { tap } from 'rxjs';

import { ConnectionService } from './connection.service';

/** Statuses that mean the backend could not be reached at all. */
const CONNECTION_STATUSES = new Set([0, 502, 503, 504]);

export const connectionInterceptor: HttpInterceptorFn = (req, next) => {
  const connection = inject(ConnectionService);
  return next(req).pipe(
    tap({
      next: () => connection.reportOk(),
      error: (err: unknown) => {
        if (err instanceof HttpErrorResponse && CONNECTION_STATUSES.has(err.status)) {
          connection.reportError();
        }
      },
    })
  );
};
