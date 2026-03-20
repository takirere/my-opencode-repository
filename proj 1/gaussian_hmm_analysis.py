# ==============================
# 基于 Gaussian HMM 的一维序列分析示例
# ==============================
# 依赖安装: pip install numpy matplotlib scipy

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap, BoundaryNorm
from scipy.stats import norm


def generate_piecewise_series(random_state=42):
    """
    人为构造具有明显阶段性的 1D 序列，共 600 个样本。

    阶段定义：
    - 0~199:   mean=0.00, std=0.01 (低波动平稳期)
    - 200~399: mean=0.00, std=0.05 (高波动震荡期)
    - 400~599: mean=0.02, std=0.02 (正向偏移+中等波动期)
    """
    rng = np.random.default_rng(random_state)

    seg1 = rng.normal(loc=0.00, scale=0.01, size=200)
    seg2 = rng.normal(loc=0.00, scale=0.05, size=200)
    seg3 = rng.normal(loc=0.02, scale=0.02, size=200)

    observations = np.concatenate([seg1, seg2, seg3])

    # 仅用于评估/对照，不参与训练
    true_states = np.concatenate([
        np.zeros(200, dtype=int),
        np.ones(200, dtype=int),
        np.full(200, 2, dtype=int),
    ])

    return true_states, observations


class GaussianHMM:
    """
    纯 Python/NumPy/SciPy 实现的 Gaussian HMM
    使用 Baum-Welch 算法进行无监督训练
    """
    
    def __init__(
        self,
        n_components=3,
        covariance_type="diag",
        n_iter=500,
        tol=1e-4,
        random_state=None,
        init_startprob=None,
        init_transmat=None,
    ):
        self.n_components = n_components
        self.covariance_type = covariance_type
        self.n_iter = n_iter
        self.tol = tol
        self.random_state = random_state
        self.init_startprob = init_startprob
        self.init_transmat = init_transmat
        
        self.startprob_ = None
        self.transmat_ = None
        self.means_ = None
        self.covars_ = None
        self._model_score = None
    
    def _init_params(self, X):
        """随机初始化模型参数"""
        n_samples, n_features = X.shape
        rng = np.random.default_rng(self.random_state)

        # 初始化起始概率：优先使用用户给定值，未给定则均匀初始化
        if self.init_startprob is not None:
            start = np.asarray(self.init_startprob, dtype=float)
            start = np.clip(start, 1e-12, None)
            self.startprob_ = start / start.sum()
        else:
            self.startprob_ = np.ones(self.n_components) / self.n_components

        # 初始化转移矩阵：优先使用用户给定值，未给定则随机初始化
        if self.init_transmat is not None:
            trans = np.asarray(self.init_transmat, dtype=float)
            trans = np.clip(trans, 1e-12, None)
            self.transmat_ = trans / trans.sum(axis=1, keepdims=True)
        else:
            self.transmat_ = rng.dirichlet(np.ones(self.n_components), size=self.n_components)
        
        self.means_ = X[rng.choice(n_samples, self.n_components, replace=False)]
        
        if self.covariance_type == "diag":
            self.covars_ = np.tile(np.var(X, axis=0), (self.n_components, 1))
        else:
            self.covars_ = np.tile(np.cov(X.T), (self.n_components, 1, 1))
    
    def _compute_log_likelihood(self, X):
        """计算每个时刻、每个状态的对数发射概率"""
        log_prob = np.zeros((X.shape[0], self.n_components))
        for i in range(self.n_components):
            if self.covariance_type == "diag":
                log_prob[:, i] = norm.logpdf(X, loc=self.means_[i], 
                                              scale=np.sqrt(self.covars_[i])).ravel()
            else:
                log_prob[:, i] = norm.logpdf(X, loc=self.means_[i], 
                                              scale=np.sqrt(self.covars_[i, 0, 0])).ravel()
        return log_prob
    
    def _forward_backward(self, X, log_fwd, log_backward, log_transmat, log_startprob):
        """前向-后向算法计算gamma和xi"""
        n_samples = X.shape[0]
        n_states = self.n_components
        
        log_gamma = log_fwd + log_backward
        log_gamma -= np.max(log_gamma, axis=1, keepdims=True)
        gamma = np.exp(log_gamma)
        
        xi = np.zeros((n_samples - 1, n_states, n_states))
        for t in range(n_samples - 1):
            for i in range(n_states):
                for j in range(n_states):
                    xi[t, i, j] = log_fwd[t, i] + log_transmat[i, j] + \
                                  log_backward[t + 1, j] + \
                                  norm.logpdf(X[t + 1], self.means_[j], 
                                             np.sqrt(self.covars_[j])).ravel()
            xi[t] -= np.max(xi[t])
            xi[t] = np.exp(xi[t])
            xi[t] /= xi[t].sum()
        
        return gamma, xi
    
    def _viterbi(self, X, log_transmat, log_startprob):
        """Viterbi 算法解码最可能的状态序列"""
        n_samples = X.shape[0]
        n_states = self.n_components
        
        log_prob = self._compute_log_likelihood(X)
        
        viterbi = np.zeros((n_samples, n_states))
        backpointer = np.zeros((n_samples, n_states), dtype=int)
        
        viterbi[0] = log_startprob + log_prob[0]
        
        for t in range(1, n_samples):
            for j in range(n_states):
                scores = viterbi[t-1] + log_transmat[:, j]
                backpointer[t, j] = np.argmax(scores)
                viterbi[t, j] = np.max(scores) + log_prob[t, j]
        
        best_path = np.zeros(n_samples, dtype=int)
        best_path[-1] = np.argmax(viterbi[-1])
        
        for t in range(n_samples - 2, -1, -1):
            best_path[t] = backpointer[t + 1, best_path[t + 1]]
        
        return best_path, np.max(viterbi[-1])
    
    def fit(self, X):
        """使用 Baum-Welch 算法训练模型"""
        X = np.atleast_2d(X)
        n_samples, n_features = X.shape
        
        self._init_params(X)
        
        log_transmat = np.log(self.transmat_ + 1e-10)
        log_startprob = np.log(self.startprob_ + 1e-10)
        
        for iteration in range(self.n_iter):
            log_prob = self._compute_log_likelihood(X)
            
            # 前向算法
            log_fwd = np.zeros((n_samples, self.n_components))
            log_fwd[0] = log_startprob + log_prob[0]
            for t in range(1, n_samples):
                for j in range(self.n_components):
                    log_fwd[t, j] = np.max(log_fwd[t-1] + log_transmat[:, j]) + log_prob[t, j]
                log_fwd[t] -= np.max(log_fwd[t])
            
            # 后向算法
            log_backward = np.zeros((n_samples, self.n_components))
            for t in range(n_samples - 2, -1, -1):
                for i in range(self.n_components):
                    log_backward[t, i] = np.max(log_transmat[i] + log_prob[t+1] + log_backward[t+1])
                log_backward[t] -= np.max(log_backward[t])
            
            # 计算 gamma (状态后验概率)
            log_gamma = log_fwd + log_backward
            log_gamma -= np.max(log_gamma, axis=1, keepdims=True)
            gamma = np.exp(log_gamma)
            
            # 更新参数
            self.startprob_ = gamma[0] / gamma[0].sum()
            log_startprob = np.log(self.startprob_ + 1e-10)
            
            for i in range(self.n_components):
                self.means_[i] = (gamma[:, i].dot(X)) / (gamma[:, i].sum() + 1e-10)
                diff = X - self.means_[i]
                self.covars_[i] = (gamma[:, i].dot(diff * diff)) / (gamma[:, i].sum() + 1e-10)
            
            # 更新转移矩阵
            xi_sum = np.zeros((self.n_components, self.n_components))
            for t in range(n_samples - 1):
                for i in range(self.n_components):
                    for j in range(self.n_components):
                        xi_sum[i, j] += np.exp(log_fwd[t, i] + log_transmat[i, j] + 
                                               log_prob[t+1, j] + log_backward[t+1, j] - 
                                               np.max(log_fwd[t] + log_backward[t]))
            
            xi_sum += 1e-10
            self.transmat_ = xi_sum / xi_sum.sum(axis=1, keepdims=True)
            log_transmat = np.log(self.transmat_ + 1e-10)
            
            current_score = np.max(log_fwd[-1])
            if iteration > 0 and abs(current_score - self._model_score) < self.tol:
                break
            self._model_score = current_score
        
        return self
    
    def predict(self, X):
        """使用 Viterbi 算法预测最可能的状态序列"""
        X = np.atleast_2d(X)
        log_transmat = np.log(self.transmat_ + 1e-10)
        log_startprob = np.log(self.startprob_ + 1e-10)
        return self._viterbi(X, log_transmat, log_startprob)[0]
    
    def decode(self, X, algorithm="viterbi"):
        """解码，返回 (log_probability, state_sequence)"""
        X = np.atleast_2d(X)
        log_transmat = np.log(self.transmat_ + 1e-10)
        log_startprob = np.log(self.startprob_ + 1e-10)
        states, log_prob = self._viterbi(X, log_transmat, log_startprob)
        return log_prob, states
    
    def score(self, X):
        """计算模型对数据的对数似然"""
        X = np.atleast_2d(X)
        log_prob = self._compute_log_likelihood(X)
        log_fwd = np.zeros((X.shape[0], self.n_components))
        log_fwd[0] = np.log(self.startprob_ + 1e-10) + log_prob[0]
        for t in range(1, X.shape[0]):
            for j in range(self.n_components):
                log_fwd[t, j] = np.max(log_fwd[t-1] + np.log(self.transmat_[:, j] + 1e-10)) + log_prob[t, j]
        return np.max(log_fwd[-1])


def enforce_min_state_duration(states, min_duration=20):
    """
    对 Viterbi 解码结果做后处理：
    将持续长度小于 min_duration 的短片段合并到相邻片段，减少频繁翻转。
    """
    smoothed = states.copy()

    def get_segments(arr):
        segments = []
        start = 0
        for i in range(1, len(arr)):
            if arr[i] != arr[i - 1]:
                segments.append((start, i, arr[start]))
                start = i
        segments.append((start, len(arr), arr[start]))
        return segments

    changed = True
    while changed:
        changed = False
        segments = get_segments(smoothed)
        if len(segments) <= 1:
            break

        for idx, (start, end, state_id) in enumerate(segments):
            seg_len = end - start
            if seg_len >= min_duration:
                continue

            if idx == 0:
                target_state = segments[idx + 1][2]
            elif idx == len(segments) - 1:
                target_state = segments[idx - 1][2]
            else:
                prev_len = segments[idx - 1][1] - segments[idx - 1][0]
                next_len = segments[idx + 1][1] - segments[idx + 1][0]
                target_state = segments[idx - 1][2] if prev_len >= next_len else segments[idx + 1][2]

            smoothed[start:end] = target_state
            changed = True
            break

    return smoothed


def main():
    # ------------------------------
    # 1) 分段生成模拟一维时间序列（长度600，3个阶段）
    # ------------------------------
    true_states, obs = generate_piecewise_series(random_state=123)
    n_samples = len(obs)

    X = obs.reshape(-1, 1)

    # ------------------------------
    # 2) 构建并训练 Gaussian HMM（无监督）
    #    使用“对角占优”转移矩阵初始化，鼓励状态连续性
    # ------------------------------
    init_startprob = np.array([0.98, 0.01, 0.01])
    init_transmat = np.array([
        [0.985, 0.010, 0.005],
        [0.010, 0.980, 0.010],
        [0.005, 0.010, 0.985],
    ])

    model = GaussianHMM(
        n_components=3,
        covariance_type="diag",
        n_iter=800,
        tol=1e-5,
        random_state=123,
        init_startprob=init_startprob,
        init_transmat=init_transmat,
    )

    model.fit(X)

    # ------------------------------
    # 3) 使用 Viterbi 解码最可能隐藏状态序列
    # ------------------------------
    logprob, pred_states = model.decode(X, algorithm="viterbi")
    smoothed_states = enforce_min_state_duration(pred_states, min_duration=20)

    # ------------------------------
    # 4) 打印训练后的关键参数
    # ------------------------------
    print("===== Gaussian HMM Training Results =====")
    print(f"Log-likelihood (Viterbi path): {logprob:.4f}\n")

    print("Transition Matrix (A):")
    print(model.transmat_)
    print()

    print("Gaussian Means:")
    print(model.means_.ravel())
    print()

    print("Gaussian Variances:")
    print(model.covars_.ravel())
    print()

    # ------------------------------
    # 5) 可视化：上图观测序列，下图状态颜色块
    # ------------------------------
    fig, axes = plt.subplots(
        2, 1, figsize=(14, 7), sharex=True,
        gridspec_kw={"height_ratios": [3, 1]}
    )

    axes[0].plot(obs, color="black", linewidth=1.0, label="Observation")
    axes[0].set_title("1D Time Series with HMM Predicted Hidden States (Viterbi)", fontsize=13)
    axes[0].set_ylabel("Value")
    axes[0].grid(alpha=0.25)
    axes[0].legend(loc="upper right")
    axes[0].axvline(200, color="gray", linestyle="--", alpha=0.7)
    axes[0].axvline(400, color="gray", linestyle="--", alpha=0.7)

    cmap = ListedColormap(["#4C78A8", "#F58518", "#54A24B"])
    norm_map = BoundaryNorm([-0.5, 0.5, 1.5, 2.5], cmap.N)
    x_edges = np.arange(n_samples + 1)
    y_edges = np.array([0.0, 1.0])
    state_band = smoothed_states.reshape(1, -1)
    im = axes[1].pcolormesh(
        x_edges,
        y_edges,
        state_band,
        cmap=cmap,
        norm=norm_map,
        shading="flat",
    )

    axes[1].set_yticks([])
    axes[1].set_xlabel("Time Step")
    axes[1].set_title("Viterbi Decoded Hidden State Sequence (Color Bands)", fontsize=11)
    axes[1].set_xlim(0, n_samples)
    axes[1].axvline(200, color="white", linestyle="--", alpha=0.9, linewidth=1.0)
    axes[1].axvline(400, color="white", linestyle="--", alpha=0.9, linewidth=1.0)

    cbar = plt.colorbar(im, ax=axes[1], orientation="horizontal", pad=0.25, fraction=0.08)
    cbar.set_label("Hidden State Index")
    cbar.set_ticks([0, 1, 2])

    plt.tight_layout()
    plt.show()


if __name__ == "__main__":
    main()
