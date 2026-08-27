import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

/** Tracks whether the backend is unreachable (network/connection errors). */
@Injectable({ providedIn: 'root' })
export class ConnectionService {
  private down = new BehaviorSubject<boolean>(false);
  down$ = this.down.asObservable();

  reportError(): void {
    this.down.next(true);
  }

  reportOk(): void {
    this.down.next(false);
  }
}
