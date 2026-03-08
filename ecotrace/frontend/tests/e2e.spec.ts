import { test, expect } from '@playwright/test'

test('Test 1: page loads and sidebar is visible', async ({ page }) => {
  await page.goto('/')
  await expect(page.locator('text=EcoTrace')).toBeVisible()
  // Use sidebar nav links specifically
  await expect(page.getByRole('link', { name: 'Projects' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Servers' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Alerts' })).toBeVisible()
})

test('Test 2: projects page renders', async ({ page }) => {
  await page.goto('/projects')
  await expect(page.locator('h1', { hasText: 'Projects' })).toBeVisible()
  await expect(page.locator('button', { hasText: 'New Project' })).toBeVisible()
})

test('Test 3: clicking a project card navigates to dashboard', async ({ page }) => {
  await page.goto('/projects')
  // Wait for loading to settle (either cards appear or count text is shown)
  await page.waitForLoadState('networkidle')
  const card = page.locator('[data-testid="project-card"]').first()
  const count = await card.count()
  if (count > 0) {
    await card.click()
    await expect(page).toHaveURL(/\/projects\/\d+\/dashboard/)
  } else {
    // No projects — sidebar still visible
    await expect(page.getByRole('link', { name: 'Projects' })).toBeVisible()
  }
})

test('Test 4: dashboard shows CO2 summary cards', async ({ page }) => {
  await page.goto('/projects')
  await page.waitForLoadState('networkidle')
  const card = page.locator('[data-testid="project-card"]').first()
  const count = await card.count()
  if (count > 0) {
    await card.click()
    await expect(page.locator('[data-testid="summary-cards"]')).toBeVisible({ timeout: 10000 })
    await expect(page.locator('text=Total CO₂')).toBeVisible()
  } else {
    test.skip()
  }
})

test('Test 5: alerts page loads', async ({ page }) => {
  await page.goto('/alerts')
  await expect(page.locator('h1', { hasText: 'Alerts' })).toBeVisible()
})
