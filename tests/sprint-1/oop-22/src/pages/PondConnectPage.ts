import { expect, type Locator, type Page } from '@playwright/test';

export class PondConnectPage {
  public readonly page: Page;
  public readonly heading: Locator;
  public readonly backLink: Locator;
  public readonly demoBadge: Locator;
  public readonly pondIdInput: Locator;
  public readonly tokenInput: Locator;
  public readonly presetPond01Button: Locator;
  public readonly presetPond02Button: Locator;
  public readonly submitButton: Locator;
  public readonly changeSessionButton: Locator;
  public readonly form: Locator;

  constructor(page: Page) {
    this.page = page;
    this.heading = page.getByRole('heading', { level: 1 });
    this.backLink = page.getByRole('link', { name: /Cổng Người nuôi/ });
    this.demoBadge = page.getByText('Dữ liệu mô phỏng');
    this.pondIdInput = page.getByLabel('Mã ao (UUID)');
    this.tokenInput = page.getByLabel('Token kết nối');
    this.presetPond01Button = page.getByRole('button', { name: /Ao 01/ });
    this.presetPond02Button = page.getByRole('button', { name: /Ao 02/ });
    this.submitButton = page.getByRole('button', { name: 'Kết nối với ao' });
    this.changeSessionButton = page.getByRole('button', { name: 'Đổi ao hoặc cập nhật token' });
    this.form = page.locator('form.pond-form');
  }

  async goto(baseUrl: string, pondId?: string): Promise<void> {
    const target = pondId ? `${baseUrl}/farmer/ponds/${pondId}` : `${baseUrl}/farmer/ponds`;
    await this.page.goto(target, { waitUntil: 'domcontentloaded' });
  }

  async connect(pondId: string, token: string): Promise<void> {
    await expect(this.pondIdInput).toBeVisible();
    await this.pondIdInput.fill(pondId);
    await this.tokenInput.fill(token);
    await this.submitButton.click();
  }

  async isFormValid(): Promise<boolean> {
    return this.form.evaluate((el) => (el as HTMLFormElement).checkValidity());
  }
}
