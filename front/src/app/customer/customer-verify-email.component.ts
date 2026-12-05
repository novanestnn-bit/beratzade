import { Component, inject, OnInit, signal } from '@angular/core';
import { ActivatedRoute, RouterLink } from '@angular/router';
import { TranslateModule, TranslateService } from '@ngx-translate/core';
import { ApiService } from '../services/api.service';
import { ApiErrorMessageService } from '../services/api-error-message.service';

@Component({
  selector: 'app-customer-verify-email',
  standalone: true,
  imports: [RouterLink, TranslateModule],
  template: `
    <div class="auth-page">
      <div class="auth-card">
        <div class="auth-header">
          <h1>{{ 'CUSTOMER_AUTH.VERIFY_TITLE' | translate }}</h1>
        </div>
        @if (loading()) {
          <p data-testid="customer-verify-working">{{ 'CUSTOMER_AUTH.VERIFY_WORKING' | translate }}</p>
        } @else if (ok()) {
          <div class="success-banner" data-testid="customer-verify-success">{{ message() }}</div>
          <div class="auth-actions-foot">
            <a routerLink="/customer/login" data-testid="customer-verify-go-login">{{ 'CUSTOMER_AUTH.GO_LOGIN' | translate }}</a>
          </div>
        } @else {
          <div class="error-banner" data-testid="customer-verify-error">{{ message() }}</div>
          <div class="auth-actions-foot">
            <a routerLink="/customer/login">{{ 'CUSTOMER_AUTH.GO_LOGIN' | translate }}</a>
          </div>
        }
      </div>
    </div>
  `,
  styles: [`
    .auth-page {
      min-height: 100vh;
      display: flex;
      align-items: center;
      justify-content: center;
      padding: clamp(1rem, 5vw, 3rem);
      color: #1d1d1f;
      background: radial-gradient(ellipse at top, #fff 0%, #f5f5f7 72%);
    }
    .auth-card {
      width: 100%;
      max-width: 440px;
      background: #fff;
      border: 1px solid #e8e8ed;
      border-radius: 24px;
      box-shadow: 0 18px 55px rgba(0,0,0,.07);
      padding: clamp(1.5rem, 6vw, 2.75rem);
      text-align: center;
    }
    .auth-header h1 { font-size: clamp(1.8rem, 5vw, 2.2rem); letter-spacing: -.04em; font-weight: 650; margin-bottom: 1.25rem; }
    .error-banner {
      background: #fff1f0;
      color: #a61b1b;
      padding: var(--space-3) var(--space-4);
      border-radius: 12px;
      font-size: 0.875rem;
      margin-bottom: var(--space-4);
    }
    .success-banner {
      background: #effaf1;
      color: #248a3d;
      padding: var(--space-3) var(--space-4);
      border-radius: 12px;
      font-size: 0.9375rem;
      margin-bottom: var(--space-4);
    }
    .auth-actions-foot a {
      color: #06c;
      font-weight: 500;
      text-decoration: none;
    }
  `],
})
export class CustomerVerifyEmailComponent implements OnInit {
  private route = inject(ActivatedRoute);
  private api = inject(ApiService);
  private apiErr = inject(ApiErrorMessageService);
  private translate = inject(TranslateService);

  loading = signal(true);
  ok = signal(false);
  message = signal('');

  ngOnInit(): void {
    const token = this.route.snapshot.queryParamMap.get('token') || '';
    if (!token) {
      this.loading.set(false);
      this.ok.set(false);
      this.message.set(this.translate.instant('CUSTOMER_AUTH.VERIFY_FAILED'));
      return;
    }
    this.api.customerVerifyEmail(token).subscribe({
      next: () => {
        this.loading.set(false);
        this.ok.set(true);
        this.message.set(this.translate.instant('CUSTOMER_AUTH.VERIFY_SUCCESS'));
      },
      error: (err) => {
        this.loading.set(false);
        this.ok.set(false);
        this.message.set(this.apiErr.fromHttpError(err, 'CUSTOMER_AUTH.VERIFY_FAILED'));
      },
    });
  }
}
