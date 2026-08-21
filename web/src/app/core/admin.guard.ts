import { inject } from '@angular/core';
import { CanActivateFn, Router, UrlTree } from '@angular/router';
import { catchError, map, Observable, of } from 'rxjs';
import { AuthService } from './auth.service';

export const adminGuard: CanActivateFn = (): Observable<boolean | UrlTree> => {
  const auth = inject(AuthService);
  const router = inject(Router);
  if (!auth.isLoggedIn) {
    return of(router.createUrlTree(['/login']));
  }
  return auth.loadMe().pipe(
    map((u) => (u.is_admin ? true : router.createUrlTree(['/documents']))),
    catchError(() => of(router.createUrlTree(['/login']))),
  );
};
