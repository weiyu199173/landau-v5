export const PHASE_OPTIONS = [0, 90, 180] as const
export const RATIO_OPTIONS = [1, 0.5] as const

export type Phase = (typeof PHASE_OPTIONS)[number]
export type Ratio = (typeof RATIO_OPTIONS)[number]
export type WaveKey = `${Phase}-${Ratio}`

export interface WaveResult {
  amplitude: number
  amplitudeText: string
  conclusion: string
  explanation: string
}

export function calculateAmplitude(phase: Phase, ratio: Ratio): number {
  const radians = (phase * Math.PI) / 180
  return Math.sqrt(1 + ratio * ratio + 2 * ratio * Math.cos(radians))
}

export function ratioLabel(ratio: Ratio): string {
  return ratio === 1 ? 'A' : 'A/2'
}

export function describeWave(phase: Phase, ratio: Ratio): WaveResult {
  const amplitude = calculateAmplitude(phase, ratio)
  const equalAmplitude = ratio === 1
  let conclusion = '同相叠加，振幅相加'
  let explanation = '两列波在每个位置同向偏离，合成振幅等于两列振幅之和。'

  if (phase === 90 && equalAmplitude) {
    conclusion = '错相四分之一周期'
    explanation = '等幅两列波相差 90°，合成振幅为 √2A，相位也发生改变。'
  } else if (phase === 180 && equalAmplitude) {
    conclusion = '等幅反相，全程相消'
    explanation = '每个位置的位移都大小相等、方向相反，因此合成波始终为零。'
  } else if (phase === 90) {
    conclusion = '错相且振幅不等'
    explanation = '第二列振幅减半后，合成振幅为 √1.25A，约为 1.12A。'
  } else if (phase === 180) {
    conclusion = '只能减弱，不能相消'
    explanation = '反相时位移相减，但两列振幅不等，仍剩余 0.50A，不能全程相消。'
  } else if (!equalAmplitude) {
    conclusion = '同相但振幅不等'
    explanation = '两列波仍然同向叠加，合成振幅为 A + A/2 = 1.50A。'
  }

  return {
    amplitude,
    amplitudeText: `${amplitude.toFixed(2)}A`,
    conclusion,
    explanation,
  }
}

export function parsePhase(value: unknown): Phase {
  return value === '90' || value === 90 ? 90 : value === '180' || value === 180 ? 180 : 0
}

export function parseRatio(value: unknown): Ratio {
  return value === '0.5' || value === 0.5 ? 0.5 : 1
}
