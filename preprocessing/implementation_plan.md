# WP1 — Tái hiện [C1] + Kiểm định H1/N2 (Final Plan v4)

> [!NOTE]
> **v4 (13/08) — Final version.**
> v3 changes: Sprint 0 (Complex validation), S0 baseline (LOTO), IQR per-muscle.
> v4 changes: Go/No-Go formula chốt, Wilcoxon paired test, FCF limitation note.

---

## Sprint 0 [MỚI] — Visual Validation: Complex tasks có bị over-segmentation không?

### Vấn đề bạn phát hiện (đúng)

| Muscle | Uni-articular (reps/trial) | Complex "_C" (reps/trial) | Ratio |
|---|---|---|---|
| Deltoid Anterior | 45–50 | 136–167 | **3.0–3.3×** |
| Deltoid Posterior | 36–169 | 129–186 | **~1.1–3.6×** |

Có 2 giải thích:
1. **Sinh lý bình thường**: Complex (compound exercise, nhẹ tải hơn) thực sự có chu kỳ ngắn hơn
2. **Over-segmentation**: Tín hiệu Complex nhiễu hơn → peaks giả → rep giả

### Bước kiểm tra bắt buộc

Vẽ overlay biên rep cho **3 trial Complex có reps/trial cao nhất**:
- Subject 11 hoặc 12 × Trial thuộc nhóm `_C` (Deltoid Anterior C hoặc Posterior C)
- So sánh trực quan với cùng subject × trial uni-articular tương ứng

```python
# Tìm top 3 trial Complex có N_total cao nhất
complex_trials = df[df['movement_type']=='complex'].groupby(
    ['subject','trial','muscle'])['N_total'].first().nlargest(6)
print(complex_trials)

# Vẽ overlay cho mỗi trial
for (subj, trial, muscle), n in complex_trials.head(3).items():
    plot_rep_segmentation(subj, trial)  # hàm từ Cell 7 notebook
```

### Quyết định

> [!IMPORTANT]
> **Nếu visual check thấy > 30% rep giả** trong Complex tasks:
> → **Loại toàn bộ `_C` trials** khỏi training data cho Sprint 2–4.
> Chỉ dùng 6 uni-articular muscles (vẫn đủ ~5,000 reps).
> Lý do: thà ít data sạch hơn nhiều data nhiễu.
>
> **Nếu segmentation chính xác** → giữ nguyên, ghi chú vào paper rằng
> "Complex tasks có cycle time ~1.2–1.5s, ngắn hơn uni-articular ~2s, phù hợp với tempo cao hơn."

---

## Sprint 1 — Preprocessing & Splits

### Outlier filter (giữ IQR per-muscle — phản biện z-score)

> [!TIP]
> **Phản biện:** Bạn đề xuất z-score per-muscle thay IQR per-muscle.
> Tôi giữ IQR vì: mỗi muscle chỉ có **13 data points** (13 subjects). Với n=13,
> `std()` rất bất ổn (1 outlier cực đoan kéo std tăng 2-3×, che giấu chính outlier đó).
> IQR (dựa vào quartile) inherently robust với n nhỏ — đây là lý do Tukey fence
> được phát minh thay vì dùng Z-score.

```python
def filter_outlier_trials(df, min_reps=10):
    """
    IQR Tukey fence per-muscle.
    Với n=13 subjects/muscle, IQR robust hơn std.
    """
    trial_n = df.groupby(['subject', 'trial'])[['N_total', 'muscle']].first().reset_index()
    valid_indices = []

    for muscle, grp in trial_n.groupby('muscle'):
        Q1  = grp['N_total'].quantile(0.25)
        Q3  = grp['N_total'].quantile(0.75)
        IQR = Q3 - Q1
        lo  = max(min_reps, Q1 - 1.5 * IQR)
        hi  = Q3 + 1.5 * IQR

        valid = grp[(grp['N_total'] >= lo) & (grp['N_total'] <= hi)]
        valid_indices.extend(
            list(zip(valid['subject'].values, valid['trial'].values))
        )
        n_out = len(grp) - len(valid)
        if n_out > 0:
            print(f"  {muscle}: fence=[{lo:.0f}, {hi:.0f}], "
                  f"removed {n_out}/{len(grp)} trials")

    valid_set = set(valid_indices)
    mask = df.apply(lambda r: (r['subject'], r['trial']) in valid_set, axis=1)
    print(f"\nTotal: {len(df) - mask.sum()} reps removed ({len(df)} → {mask.sum()})")
    return df[mask].copy()
```

### Feature Sets & Targets

```python
F0_COLS = ['MNF_max','MNF_min','MNF_mean','MDF_max','MDF_min','MDF_mean',
           'TP_max','TP_min','TP_mean','RMS_max','RMS_min','RMS_mean']
F1_COLS = [c + '_N1' for c in F0_COLS]
F3_COLS = F1_COLS + ['rep_duration_s']

TARGET_FCF = 'FCF'
TARGET_RIR = 'RIR_clipped'
```

---

## Sprint 2 — Models: S0 (Subject-specific) + B0–B3 (LOSO)

### Vấn đề 3 (bạn phát hiện): [C1] dùng subject-specific, ta dùng LOSO

**Đây là phát hiện xuất sắc nhất.** [C1] RMSE 20.8% là từ model train+test **trên cùng 1 người**. LOSO test trên người chưa gặp — khó hơn hẳn. So sánh trực tiếp sẽ bị reviewer bắt lỗi.

→ Giải pháp: **chạy cả 2 protocol song song**.

### Phản biện split strategy cho S0

> [!WARNING]
> **Vấn đề với temporal split bạn đề xuất:**
> ```python
> sub_df = df[df['subject']==subj].sort_values('rep_idx')
> train, test = sub_df.iloc[:-n_test], sub_df.iloc[-n_test:]
> ```
> Mỗi subject có **12 trials** (12 muscles). Nếu sort toàn bộ reps theo `rep_idx`,
> các trial bị trộn lẫn (rep_idx=1 của Trial 1 xen rep_idx=1 của Trial 5...).
> Hơn nữa, test set sẽ toàn rep cuối (FCF→1) → model chỉ cần predict "gần 1" là đúng,
> **inflating R² giả tạo**.
>
> **Giải pháp đúng: Leave-One-Trial-Out (LOTO) within subject.**
> Mỗi subject có 12 trials → train trên 11 trials, test trên 1 trial. Lặp 12 lần.
> Đây mới đúng là "subject-specific model" theo nghĩa [C1]: model đã thấy dữ liệu từ
> cùng người nhưng chưa thấy trial test cụ thể.

```python
def run_subject_specific_LOTO(model_cls, feat_cols, target_col, df,
                               model_kwargs={}, model_needs_scale=False):
    """
    S0: Subject-specific, Leave-One-Trial-Out (LOTO).
    Mỗi subject: 12 trials → train 11, test 1, lặp 12 lần.
    Đây là replication trung thực nhất của protocol [C1].
    """
    is_N1 = all('_N1' in c for c in feat_cols)
    results = []

    for subj in SUBJECTS:
        sub_df = df[df['subject'] == subj]
        trials = sorted(sub_df['trial'].unique())

        for test_trial in trials:
            train = sub_df[sub_df['trial'] != test_trial]
            test  = sub_df[sub_df['trial'] == test_trial]

            if len(train) < 10 or len(test) < 3:
                continue

            if model_needs_scale and not is_N1:
                scaler = StandardScaler()
                X_tr = scaler.fit_transform(train[feat_cols])
                X_te = scaler.transform(test[feat_cols])
            else:
                X_tr = train[feat_cols].values
                X_te = test[feat_cols].values

            model = model_cls(**model_kwargs)
            model.fit(X_tr, train[target_col].values)
            y_pred = np.clip(model.predict(X_te), 0, 1)
            y_te   = test[target_col].values

            rmse = np.sqrt(mean_squared_error(y_te, y_pred))
            results.append({
                'subject'   : subj,
                'test_trial': test_trial,
                'rmse_pct'  : rmse * 100,
                'mae_pct'   : np.mean(np.abs(y_te - y_pred)) * 100,
                'r2'        : 1 - np.sum((y_te-y_pred)**2) / (np.sum((y_te-y_te.mean())**2)+1e-9),
                'n_test'    : len(y_te),
            })

    return pd.DataFrame(results)
```

### LOSO-CV (B0–B3, giữ nguyên)

```python
def run_loso(model_cls, feat_cols, target_col, df, model_kwargs={},
             model_needs_scale=False):
    """
    LOSO-CV: train trên 12 subjects, test trên 1 subject chưa gặp.
    Scale logic: F0 + LR/MLP → scale; F1 hoặc tree → không scale.
    """
    is_N1 = all('_N1' in c for c in feat_cols)
    results = []

    for test_subj in SUBJECTS:
        train = df[df['subject'] != test_subj]
        test  = df[df['subject'] == test_subj]

        if model_needs_scale and not is_N1:
            scaler = StandardScaler()
            X_tr = scaler.fit_transform(train[feat_cols])
            X_te = scaler.transform(test[feat_cols])
        else:
            X_tr = train[feat_cols].values
            X_te = test[feat_cols].values

        model = model_cls(**model_kwargs)
        model.fit(X_tr, train[target_col].values)
        y_pred = np.clip(model.predict(X_te), 0, 1)
        y_te   = test[target_col].values

        rmse = np.sqrt(mean_squared_error(y_te, y_pred))
        results.append({
            'test_subject': test_subj,
            'rmse_pct': rmse * 100,
            'mae_pct' : np.mean(np.abs(y_te - y_pred)) * 100,
            'r2'      : 1 - np.sum((y_te-y_pred)**2) / (np.sum((y_te-y_te.mean())**2)+1e-9),
            'n_test'  : len(y_te),
        })
    return pd.DataFrame(results)
```

### Chạy toàn bộ models

```python
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor

# ── S0: Subject-specific LOTO (apples-to-apples vs [C1]) ─────────
s0_lr_f0  = run_subject_specific_LOTO(Ridge, F0_COLS, TARGET_FCF, df,
                                       {'alpha':1.0}, model_needs_scale=True)
s0_lr_f1  = run_subject_specific_LOTO(Ridge, F1_COLS, TARGET_FCF, df,
                                       {'alpha':1.0})
s0_rf_f1  = run_subject_specific_LOTO(RandomForestRegressor, F1_COLS, TARGET_FCF, df,
                                       {'n_estimators':200,'max_depth':10,'n_jobs':-1,'random_state':42})
s0_xgb_f1 = run_subject_specific_LOTO(XGBRegressor, F1_COLS, TARGET_FCF, df,
                                       {'n_estimators':300,'max_depth':6,'learning_rate':0.05,
                                        'subsample':0.8,'colsample_bytree':0.8,'verbosity':0,'random_state':42})

# ── B0–B3: LOSO cross-subject (contribution mới) ─────────────────
b0 = run_loso(Ridge, F0_COLS, TARGET_FCF, df, {'alpha':1.0}, model_needs_scale=True)
b1 = run_loso(Ridge, F1_COLS, TARGET_FCF, df, {'alpha':1.0})
b2_f0 = run_loso(RandomForestRegressor, F0_COLS, TARGET_FCF, df,
                  {'n_estimators':200,'max_depth':10,'n_jobs':-1,'random_state':42})
b2_f1 = run_loso(RandomForestRegressor, F1_COLS, TARGET_FCF, df,
                  {'n_estimators':200,'max_depth':10,'n_jobs':-1,'random_state':42})
b3_f0 = run_loso(XGBRegressor, F0_COLS, TARGET_FCF, df,
                  {'n_estimators':300,'max_depth':6,'learning_rate':0.05,
                   'subsample':0.8,'colsample_bytree':0.8,'verbosity':0,'random_state':42})
b3_f1 = run_loso(XGBRegressor, F1_COLS, TARGET_FCF, df,
                  {'n_estimators':300,'max_depth':6,'learning_rate':0.05,
                   'subsample':0.8,'colsample_bytree':0.8,'verbosity':0,'random_state':42})
```

---

## Sprint 3 — Ablation Table (2 bảng)

### Bảng 1: Subject-Specific (so sánh ngang hàng với [C1])

```
| Model       | Features | RMSE% (S0-LOTO) | [C1] Reference |
|-------------|----------|------------------|----------------|
| LR          | F0 (raw) | ???              | —              |
| LR          | F1 (N1)  | ???              | —              |
| RF          | F1 (N1)  | ???              | 23.3%          |
| XGBoost     | F1 (N1)  | ???              | 24.8%          |
| CNN (S4)    | F1 (N1)  | ???              | 20.8%          |
```

### Bảng 2: LOSO Cross-Subject (đóng góp mới, không có trong [C1])

```
| Model       | Features | RMSE% (LOSO)    | Δ vs S0        |
|-------------|----------|------------------|----------------|
| LR          | F0       | ???              | ???pp           |
| LR          | F1 (N1)  | ???              | ???pp           |
| RF          | F0       | ???              | ???pp           |
| RF          | F1 (N1)  | ???              | ???pp           |
| XGBoost     | F0       | ???              | ???pp           |
| XGBoost     | F1 (N1)  | ???              | ???pp           |
```

> [!IMPORTANT]
> **Diễn giải kết quả trong paper (critical framing):**
>
> - **Bảng 1** trả lời: "Phương pháp của chúng tôi có beat [C1] trên cùng điều kiện không?"
> - **Bảng 2** trả lời: "Phương pháp của chúng tôi generalize sang người lạ tốt thế nào?"
>   (đây là đóng góp mới mà [C1] không có)
> - **Cột Δ vs S0** trả lời: "LOSO khó hơn subject-specific bao nhiêu?"
>   Kỳ vọng: RMSE LOSO > RMSE S0 ~3-8pp. Nếu gap nhỏ → N1 normalization đang giúp generalize.

### Kiểm định ý nghĩa thống kê (Wilcoxon paired test)

Với LOSO 13-fold hoặc S0-LOTO, mỗi cặp model cho ra 13 (hoặc 156) giá trị RMSE
**matched theo cùng subject/trial**. Đây là thiết kế paired hoàn hảo:

```python
from scipy.stats import wilcoxon

def compare_paired(res_a, res_b, merge_key='test_subject', alpha=0.05):
    """
    Wilcoxon signed-rank test cho 2 kết quả LOSO/LOTO paired.
    Dùng cho mọi so sánh trong ablation: F0 vs F1, LR vs RF, single vs dual-head.
    """
    merged = res_a.merge(res_b, on=merge_key, suffixes=('_a', '_b'))
    diff   = merged['rmse_pct_a'] - merged['rmse_pct_b']
    stat, pval = wilcoxon(diff, alternative='two-sided')

    sig = 'CÓ' if pval < alpha else 'KHÔNG'
    print(f"  Δ RMSE = {diff.mean():+.2f}pp ± {diff.std():.2f}, "
          f"Wilcoxon p={pval:.4f} → {sig} ý nghĩa thống kê (α={alpha})")
    return {'delta_mean': diff.mean(), 'delta_std': diff.std(),
            'wilcoxon_stat': stat, 'p_value': pval, 'significant': pval < alpha}

# Dùng cho bảng ablation — mọi cặp so sánh đều phải có p-value:
print("H1 (N1 effect trên LR):")
compare_paired(b0, b1)             # F0 vs F1, LR

print("H1 (N1 effect trên RF):")
compare_paired(b2_f0, b2_f1)       # F0 vs F1, RF

print("Model comparison (RF vs XGB, F1):")
compare_paired(b2_f1, b3_f1)       # RF vs XGB, cùng F1
```

> [!TIP]
> **Tại sao Wilcoxon thay vì paired t-test?** Với n=13, không thể giả định RMSE differences
> tuân theo phân phối chuẩn. Wilcoxon là non-parametric, robust với n nhỏ — cùng logic
> với việc dùng IQR thay z-score ở outlier filter.

### Go/No-Go Criteria (chốt công thức)

> [!CAUTION]
> **Tiêu chí Go/No-Go từ thầy mentor: "N1 phải cải thiện RMSE ≥15%".**
> Hiểu đúng: **relative reduction**, không phải absolute percentage points.
>
> Công thức chính xác:
> $$\text{Relative Improvement} = \frac{\text{RMSE}_{F0} - \text{RMSE}_{F1}}{\text{RMSE}_{F0}} \geq 0.15$$
>
> Ví dụ: nếu RMSE_F0 = 24% → cần RMSE_F1 ≤ 20.4% để pass.
> Nếu RMSE_F0 = 30% → cần RMSE_F1 ≤ 25.5%.
>
> **⚠️ Cần xác nhận lại với thầy trước Sprint 3** — nếu thầy dùng absolute pp
> thì ngưỡng dễ hơn nhiều, nhưng nếu dùng relative thì khó hơn đáng kể.

```python
def check_go_no_go(rmse_f0, rmse_f1, threshold=0.15):
    """Kiểm tra tiêu chí Go/No-Go: relative improvement ≥ threshold."""
    improvement = (rmse_f0 - rmse_f1) / rmse_f0
    passed = improvement >= threshold
    print(f"  RMSE F0={rmse_f0:.2f}% → F1={rmse_f1:.2f}%")
    print(f"  Relative improvement: {improvement*100:.1f}% "
          f"(threshold: {threshold*100:.0f}%) → {'✅ GO' if passed else '❌ NO-GO'}")
    return passed, improvement

# Chạy sau Sprint 3:
for model_name, res_f0, res_f1 in [
    ('LR',  b0, b1), ('RF', b2_f0, b2_f1), ('XGB', b3_f0, b3_f1)]:
    print(f"\n{model_name}:")
    check_go_no_go(res_f0['rmse_pct'].mean(), res_f1['rmse_pct'].mean())
```

---

## Sprint 4 — 1D-CNN Dual-head [BẮT BUỘC]

### 4A: Per-rep MLP (~2k params)

```python
class PerRepMLP(nn.Module):
    """Dual-head: FCF + RIR cùng lúc. Deploy-friendly."""
    def __init__(self, n_feat=12):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(n_feat, 32), nn.ReLU(), nn.Dropout(0.2),
            nn.Linear(32, 16),     nn.ReLU(),
        )
        self.fcf_head = nn.Linear(16, 1)
        self.rir_head = nn.Linear(16, 1)

    def forward(self, x):
        h = self.net(x)
        return (torch.sigmoid(self.fcf_head(h)),
                torch.relu(self.rir_head(h)) * 10)
```

### 4B: Sliding-window 1D-CNN (~24k params, sequence context)

```python
class SlidingCNNDualHead(nn.Module):
    """Input: 5 reps liên tiếp → predict FCF + RIR tại rep thứ 5."""
    def __init__(self, n_feat=12, hidden=32):
        super().__init__()
        self.conv = nn.Sequential(
            nn.Conv1d(n_feat, hidden, kernel_size=3, padding=1), nn.ReLU(),
            nn.Conv1d(hidden, hidden, kernel_size=3, padding=1), nn.ReLU(),
        )
        self.pool     = nn.AdaptiveAvgPool1d(1)
        self.fcf_head = nn.Linear(hidden, 1)
        self.rir_head = nn.Linear(hidden, 1)

    def forward(self, x):
        h = self.conv(x.transpose(1, 2))
        h = self.pool(h).squeeze(-1)
        return (torch.sigmoid(self.fcf_head(h)),
                torch.relu(self.rir_head(h)) * 10)
```

### Training: cả S0-LOTO và LOSO cho CNN

```python
# Sliding window: WITHIN each trial only (không cross trial)
def make_sliding_windows(df, feat_cols, window=5):
    samples = []
    for (subj, trial), grp in df.sort_values('rep_idx').groupby(['subject','trial']):
        feats = grp[feat_cols].values
        fcfs  = grp['FCF'].values
        rirs  = grp['RIR_clipped'].values
        for i in range(window, len(feats)):
            samples.append({
                'subject': subj, 'trial': trial,
                'X': feats[i-window:i],
                'y_fcf': fcfs[i-1],     # predict tại rep cuối window
                'y_rir': rirs[i-1],
            })
    return samples

# Loss: weighted sum cho dual-head (N2)
def dual_head_loss(fcf_pred, rir_pred, fcf_true, rir_true, w_fcf=0.7, w_rir=0.3):
    return w_fcf * F.mse_loss(fcf_pred, fcf_true) + \
           w_rir * F.mse_loss(rir_pred / 10, rir_true / 10)  # normalize RIR về [0,1]
```

---

## Known Limitation — ghi vào Discussion khi viết paper

> [!NOTE]
> **FCF = rep_idx / N_total cần biết trước N_total (tổng số rep của cả trial).**
>
> Khi train/test offline: hoàn toàn ổn — đây đúng cách [C1] làm, và mọi paper
> FCF estimation hiện tại đều dùng label này.
>
> Khi deploy real-time trên wearable: thiết bị không biết trước người dùng sẽ tập
> đến rep bao nhiêu → FCF dự đoán thực chất là "ước tính dựa trên pattern học
> từ người khác", chỉ verify được *sau khi set kết thúc*.
>
> **Cần ghi chủ động vào Limitations** — tránh để reviewer phát hiện.
> Đây cũng chính là motivation để RIR (đếm ngược từ failure) hữu dụng hơn FCF
> trong ứng dụng thực tế — và cũng là lý do Dual-head (N2) có giá trị.

---

## Sprint flow (v4 final)

```mermaid
flowchart LR
    S0v["Sprint 0\nVisual check\nComplex _C\nover-seg?"] --> S1
    S1["Sprint 1\nPreprocessing\nIQR per-muscle\nSplits (LOTO+LOSO)"] --> S2
    S2["Sprint 2\nS0 + B0-B3\nLR / RF / XGB\nF0 vs F1"] --> S3
    S3["Sprint 3\nAblation Tables\n+ Wilcoxon test\n+ Go/No-Go check"] --> S4
    S4["Sprint 4\nCNN Dual-head\nMLP + Sliding-CNN\nBẮT BUỘC"] --> S5
    S5["Sprint 5\nINT8 Quantize\nTFLite export\nESP32-S3 size"]
```

---

## Tham số đã chốt (v4 final)

| Tham số | Giá trị | Lý do |
|---|---|---|
| Outlier filter | **IQR per-muscle** | Robust với n=13/muscle; z-score ở n nhỏ không tin cậy |
| Evaluation S0 | **LOTO within subject** | Replicate [C1] đúng protocol; temporal split gây bias |
| Evaluation main | **13-fold LOSO** | Đóng góp mới: cross-subject generalization |
| Go/No-Go H1 | **(RMSE_F0−RMSE_F1)/RMSE_F0 ≥ 0.15** | Relative reduction, cần confirm với thầy |
| Statistical test | **Wilcoxon signed-rank (paired)** | Non-parametric, n=13 quá nhỏ cho t-test |
| Sprint 4 | **Bắt buộc** | Cần cho N2 proof + TFLite edge deployment |
| Sprint 0 | **Bắt buộc trước S2** | Nếu Complex bị over-seg → loại khỏi training |
| Scale logic | **2 chiều**: model type × feature set | F0+LR→scale; F1 hoặc tree→không scale |
| FCF limitation | **Ghi vào Discussion** | N_total không biết trước khi deploy real-time |
