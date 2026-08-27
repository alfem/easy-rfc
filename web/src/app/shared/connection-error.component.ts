import { Component } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ConnectionService } from '../core/connection.service';

/** Global popup shown when API calls fail because the backend is unreachable. */
@Component({
  selector: 'app-connection-error',
  standalone: true,
  imports: [CommonModule],
  template: `
    <div
      *ngIf="connection.down$ | async"
      class="modal d-block"
      tabindex="-1"
      style="background: rgba(0, 0, 0, 0.5); z-index: 2000;"
    >
      <div class="modal-dialog modal-dialog-centered modal-sm">
        <div class="modal-content">
          <div class="modal-header">
            <h5 class="modal-title">Connection error</h5>
          </div>
          <div class="modal-body">
            Cannot reach the backend. Check your connection and try again.
          </div>
          <div class="modal-footer">
            <button type="button" class="btn btn-secondary btn-sm" (click)="close()">Close</button>
            <button type="button" class="btn btn-primary btn-sm" (click)="retry()">Retry</button>
          </div>
        </div>
      </div>
    </div>
  `,
})
export class ConnectionErrorComponent {
  constructor(public connection: ConnectionService) {}

  close(): void {
    this.connection.reportOk();
  }

  retry(): void {
    location.reload();
  }
}
