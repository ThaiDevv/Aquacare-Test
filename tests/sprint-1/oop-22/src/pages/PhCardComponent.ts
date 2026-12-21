import { expect, type Locator, type Page } from '@playwright/test';

export class PhCardComponent {
  public readonly page: Page;
  public readonly card: Locator;
  public readonly heading: Locator;
  public readonly statusBadge: Locator;
  public readonly phNumber: Locator;
  public readonly phValueStrong: Locator;
  public readonly errorAlert: Locator;
  public readonly noticeBlock: Locator;
  public readonly noticeTitle: Locator;
  public readonly noticeHint: Locator;
  public readonly scaleBar: Locator;
  public readonly scaleMarker: Locator;
  public readonly timeContainer: Locator;
  public readonly timeLabel: Locator;
  public readonly timeElement: Locator;

  constructor(page: Page) {
    this.page = page;
    this.card = page.getByRole('article', { name: 'Độ pH' });
    this.heading = this.card.getByRole('heading', { name: 'Độ pH' });
    this.statusBadge = this.card.getByRole('status');
    this.phNumber = this.card.locator('.ph-number');
    this.phValueStrong = this.card.locator('.ph-number strong');
    this.errorAlert = this.card.getByRole('alert');
    this.noticeBlock = this.card.locator('.ph-notice');
    this.noticeTitle = this.card.locator('.ph-notice strong, .ph-error strong');
    this.noticeHint = this.card.locator('.ph-notice p, .ph-error p');
    this.scaleBar = this.card.locator('.ph-scale');
    this.scaleMarker = this.card.locator('.ph-scale i');
    this.timeContainer = this.card.locator('.ph-time');
    this.timeLabel = this.card.locator('.ph-time span');
    this.timeElement = this.card.locator('.ph-time time');
  }

  async expectConnected(): Promise<void> {
    await expect(this.card).toBeVisible();
    await expect(this.statusBadge).toHaveText('Đã kết nối');
  }

  async expectPhDisplay(expectedPh: number): Promise<void> {
    const formatted = expectedPh.toFixed(2);
    await expect(this.phNumber).toHaveText(`${formatted} pH`);
    await expect(this.scaleMarker).toBeVisible();
    const expectedPercent = (expectedPh / 14) * 100;
    const leftStyle = await this.scaleMarker.evaluate((el) => (el as HTMLElement).style.left);
    const parsedPercent = Number.parseFloat(leftStyle.replace('%', ''));
    expect(Math.abs(parsedPercent - expectedPercent)).toBeLessThan(0.2);
  }

  async expectProbeFault(expectedMessage: string): Promise<void> {
    await expect(this.card).toHaveAttribute('data-state', 'fault');
    await expect(this.errorAlert).toBeVisible();
    await expect(this.errorAlert.locator('strong')).toHaveText('Lỗi đầu dò');
    await expect(this.errorAlert.locator('p')).toHaveText(expectedMessage);
    await expect(this.phNumber).toHaveCount(0);
    await expect(this.scaleMarker).toHaveCount(0);
    await expect(this.timeLabel).toContainText('Mẫu hợp lệ gần nhất (GMT+7)');
  }

  async getTimestampSnapshot(): Promise<{ text: string; dateTime: string | null }> {
    const text = (await this.timeElement.innerText()).trim();
    const dateTime = await this.timeElement.getAttribute('datetime');
    return { text, dateTime };
  }
}
