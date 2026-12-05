import { Component, inject, OnInit, signal } from '@angular/core';
import { Router, RouterLink } from '@angular/router';
import { TranslateModule, TranslateService } from '@ngx-translate/core';
import { ApiService, CustomerInfo, CustomerOrderSummary } from '../services/api.service';
import { ApiErrorMessageService } from '../services/api-error-message.service';

@Component({
  selector: 'app-customer-home',
  standalone: true,
  imports: [RouterLink, TranslateModule],
  template: `
    <div class="page" data-testid="customer-home">
      <header class="page-header">
        <div>
          <h1>{{ 'CUSTOMER_HOME.TITLE' | translate }}</h1>
          @if (me()) {
            <p class="muted">
              {{ 'CUSTOMER_HOME.SIGNED_IN_AS' | translate }}
              <strong>{{ me()!.email }}</strong>
              Â·
              @if (me()!.email_verified) {
                <span class="ok">{{ 'CUSTOMER_HOME.EMAIL_VERIFIED' | translate }}</span>
              } @else {
                <span class="warn">{{ 'CUSTOMER_HOME.EMAIL_UNVERIFIED' | translate }}</span>
              }
            </p>
          }
        </div>
        <button type="button" class="btn-logout" (click)="logout()" data-testid="customer-logout">
          {{ 'CUSTOMER_HOME.LOGOUT' | translate }}
        </button>
      </header>

      @if (me() && !me()!.email_verified) {
        <div class="banner-warn" data-testid="customer-unverified-banner">
          <p>{{ 'CUSTOMER_AUTH.EMAIL_NOT_VERIFIED' | translate }}</p>
          <button type="button" class="btn-link" [disabled]="resendLoading()" (click)="resend()" data-testid="customer-resend-verification">
            {{ 'CUSTOMER_AUTH.RESEND_VERIFICATION' | translate }}
          </button>
          @if (resendMsg()) {
            <p class="muted">{{ resendMsg() }}</p>
          }
        </div>
      }

      <section class="orders">
        <h2>{{ 'CUSTOMER_HOME.ORDERS_TITLE' | translate }}</h2>
        <p class="muted">{{ 'CUSTOMER_HOME.ORDERS_HINT' | translate }}</p>
        @if (ordersError()) {
          <div class="error-banner">{{ ordersError() }}</div>
        } @else if (!orders().length) {
          <p data-testid="customer-orders-empty">{{ 'CUSTOMER_HOME.ORDERS_EMPTY' | translate }}</p>
        } @else {
          <table data-testid="customer-orders-table">
            <thead>
              <tr>
                <th>{{ 'CUSTOMER_HOME.COL_ID' | translate }}</th>
                <th>{{ 'CUSTOMER_HOME.COL_STATUS' | translate }}</th>
                <th>{{ 'CUSTOMER_HOME.COL_CHANNEL' | translate }}</th>
                <th>{{ 'CUSTOMER_HOME.COL_DATE' | translate }}</th>
              </tr>
            </thead>
            <tbody>
              @for (o of orders(); track o.id) {
                <tr>
                  <td>#{{ o.id }}</td>
                  <td>{{ o.status }}</td>
                  <td>{{ o.order_channel }}</td>
                  <td>{{ o.created_at || 'â€”' }}</td>
                </tr>
              }
            </tbody>
          </table>
        }
      </section>

      <p class="foot">
        <a routerLink="/">Satisfecho</a>
      </p>
    </div>
  `,
  styles: [`
    :host { display: block; min-height: 100vh; color: #1d1d1f; background: #f5f5f7; }
    .page { max-width: 900px; min-height: 100vh; margin: 0 auto; padding: clamp(2rem, 7vw, 5rem) clamp(1rem, 4vw, 2.5rem); }
    .page-header, .orders { background: #fff; border: 1px solid #e8e8ed; border-radius: 24px; box-shadow: 0 8px 30px rgba(0,0,0,.04); }
    .page-header {
      display: flex; justify-content: space-between; align-items: flex-start; gap: 1rem;
      margin-bottom: 1.25rem; padding: clamp(1.5rem, 4vw, 2.5rem);
    }
    h1 { font-size: clamp(1.8rem, 4vw, 2.5rem); letter-spacing: -.04em; font-weight: 650; margin: 0 0 .75rem; }
    h2 { font-size: 1.4rem; letter-spacing: -.025em; font-weight: 600; margin: 0 0 .5rem; }
    .muted { color: #6e6e73; font-size: .95rem; line-height: 1.6; }
    .ok { color: #248a3d; }
    .warn { color: #a15c00; }
    .btn-logout {
      padding: .7rem 1rem; border: 1px solid #d2d2d7; border-radius: 999px;
      background: #fff; color: #1d1d1f; font: inherit; font-size: .9rem; cursor: pointer;
    }
    .btn-logout:hover { background: #f5f5f7; }
    .orders { padding: clamp(1.25rem, 4vw, 2rem); }
    .orders > .muted { margin: 0 0 1.25rem; }
    [data-testid="customer-orders-empty"] { color: #6e6e73; padding: 1.25rem 0; }
    .banner-warn {
      background: #fff8e8; color: #553600; border: 1px solid #f4dfb4;
      border-radius: 16px; padding: 1.25rem 1.5rem; margin-bottom: 1.25rem;
    }
    .btn-link {
      background: none; border: none; color: #06c; font: inherit;
      font-weight: 600; cursor: pointer; padding: 0; margin-top: .5rem;
    }
    .btn-link:disabled { opacity: 0.6; }
    table { width: 100%; border-collapse: collapse; margin-top: 1rem; }
    th, td { text-align: left; padding: .9rem .75rem; border-bottom: 1px solid #e8e8ed; }
    th { color: #6e6e73; font-size: .78rem; font-weight: 600; text-transform: uppercase; letter-spacing: .05em; }
    td { font-size: .94rem; }
    tbody tr:last-child td { border-bottom: 0; }
    .error-banner {
      background: #fff1f0; color: #a61b1b; padding: 1rem; border-radius: 12px;
    }
    .foot { margin-top: 2rem; text-align: center; }
    .foot a { color: #06c; text-decoration: none; }
    .foot a:hover { text-decoration: underline; }
    @media (max-width: 560px) {
      .page-header { align-items: center; }
      .page-header .muted { overflow-wrap: anywhere; }
      .btn-logout { flex: 0 0 auto; }
      .orders { overflow-x: auto; }
      table { min-width: 520px; }
    }
  `],
})
export class CustomerHomeComponent implements OnInit {
  private api = inject(ApiService);
  private router = inject(Router);
  private apiErr = inject(ApiErrorMessageService);
  private translate = inject(TranslateService);

  me = signal<CustomerInfo | null>(null);
  orders = signal<CustomerOrderSummary[]>([]);
  ordersError = signal('');
  resendLoading = signal(false);
  resendMsg = signal('');

  ngOnInit(): void {
    this.api.getCustomerMe().subscribe({
      next: (me) => {
        this.me.set(me);
        this.loadOrders();
      },
      error: () => void this.router.navigate(['/customer/login']),
    });
  }

  private loadOrders(): void {
    this.api.getCustomerOrders().subscribe({
      next: (res) => this.orders.set(res.orders || []),
      error: (err) =>
        this.ordersError.set(this.apiErr.fromHttpError(err, 'CUSTOMER_HOME.ORDERS_EMPTY')),
    });
  }

  resend(): void {
    const email = this.me()?.email;
    if (!email) return;
    this.resendLoading.set(true);
    this.resendMsg.set('');
    this.api.customerResendVerification(email).subscribe({
      next: () => {
        this.resendLoading.set(false);
        this.resendMsg.set(this.translate.instant('CUSTOMER_AUTH.RESEND_SENT'));
      },
      error: () => {
        this.resendLoading.set(false);
        this.resendMsg.set(this.translate.instant('CUSTOMER_AUTH.RESEND_SENT'));
      },
    });
  }

  logout(): void {
    this.api.customerLogout().subscribe({
      next: () => void this.router.navigate(['/customer/login']),
      error: () => void this.router.navigate(['/customer/login']),
    });
  }
}
