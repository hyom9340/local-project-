from pathlib import Path
import nbformat as nbf

ROOT = Path(__file__).resolve().parent / "submission_cuda" / "colab"
ROOT.mkdir(parents=True, exist_ok=True)

def m(s): return nbf.v4.new_markdown_cell(s)
def c(s): return nbf.v4.new_code_cell(s)

SETUP = '''from pathlib import Path
import json, random, time
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import gymnasium as gym
import torch as th
import torch.nn as nn
from IPython.display import display, Video

SEED = 2026
random.seed(SEED); np.random.seed(SEED); th.manual_seed(SEED)
if not th.cuda.is_available():
    raise RuntimeError("In Colab choose Runtime > Change runtime type > T4 GPU, then reconnect.")
DEVICE = "cuda:0"
print("GPU:", th.cuda.get_device_name(0), "PyTorch:", th.__version__)

# Set USE_DRIVE=True for persistent checkpoints across Colab sessions.
USE_DRIVE = False
if USE_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
    BASE = Path("/content/drive/MyDrive/43008_assignment2")
else:
    BASE = Path("/content/43008_assignment2")
OUT = BASE / EXPERIMENT
for sub in ("models", "logs", "results", "figures", "videos"):
    (OUT / sub).mkdir(parents=True, exist_ok=True)
print("Output:", OUT, "Drive persistence:", USE_DRIVE)
'''

ANN = '''from stable_baselines3.common.torch_layers import BaseFeaturesExtractor

class CustomANN(BaseFeaturesExtractor):
    def __init__(self, observation_space, features_dim=128):
        super().__init__(observation_space, features_dim)
        n = int(np.prod(observation_space.shape))
        self.net = nn.Sequential(nn.Flatten(), nn.Linear(n, 128), nn.ReLU(),
                                 nn.Linear(128, 128), nn.ReLU(), nn.Linear(128, features_dim), nn.ReLU())
    def forward(self, observations):
        return self.net(observations.float())

POLICY_KWARGS = dict(features_extractor_class=CustomANN,
                     features_extractor_kwargs=dict(features_dim=128))
'''

CNN = '''from stable_baselines3.common.torch_layers import BaseFeaturesExtractor

class CustomCNN(BaseFeaturesExtractor):
    def __init__(self, observation_space, features_dim=512):
        super().__init__(observation_space, features_dim)
        channels = observation_space.shape[0]
        self.cnn = nn.Sequential(nn.Conv2d(channels, 32, 8, 4), nn.ReLU(),
                                 nn.Conv2d(32, 64, 4, 2), nn.ReLU(),
                                 nn.Conv2d(64, 64, 3, 1), nn.ReLU(), nn.Flatten())
        with th.no_grad():
            flattened = self.cnn(th.zeros((1, *observation_space.shape))).shape[1]
        self.linear = nn.Sequential(nn.Linear(flattened, features_dim), nn.ReLU())
    def forward(self, observations):
        # normalize_images=False in policy_kwargs: scale uint8 pixels here exactly once.
        return self.linear(self.cnn(observations.float() / 255.0))

POLICY_KWARGS = dict(features_extractor_class=CustomCNN,
                     features_extractor_kwargs=dict(features_dim=512), normalize_images=False)
'''

CART_ENV = '''from stable_baselines3.common.monitor import Monitor
from stable_baselines3.common.vec_env import DummyVecEnv

def make_train_env(append=True):
    def factory():
        env = gym.make("CartPole-v1")
        return Monitor(env, filename=str(OUT / "logs" / "training"), override_existing=not append)
    return DummyVecEnv([factory])

def evaluate(model=None, episodes=30, random_policy=False, offset=10000):
    env = gym.make("CartPole-v1")
    rows = []
    try:
        for i in range(episodes):
            seed = SEED + offset + i
            obs, _ = env.reset(seed=seed)
            env.action_space.seed(seed)
            total = 0.0; length = 0
            while True:
                action = env.action_space.sample() if random_policy else int(model.predict(obs, deterministic=True)[0])
                obs, reward, terminated, truncated, _ = env.step(action)
                total += float(reward); length += 1
                if terminated or truncated: break
            rows.append(dict(seed=seed, reward=total, length=length))
    finally:
        env.close()
    return pd.DataFrame(rows)

probe = gym.make("CartPole-v1")
print("Observation:", probe.observation_space, "Actions:", probe.action_space)
probe.close()
'''

ATARI_ENV = '''import ale_py
from stable_baselines3.common.atari_wrappers import AtariWrapper
from stable_baselines3.common.vec_env import DummyVecEnv, VecFrameStack, VecTransposeImage
from stable_baselines3.common.monitor import Monitor
gym.register_envs(ale_py)

def make_env(training=False, record=False, append=True):
    def factory():
        env = gym.make("ALE/Breakout-v5", frameskip=1,
                       repeat_action_probability=0.0,
                       render_mode="rgb_array" if record else None)
        env = AtariWrapper(env, screen_size=84, frame_skip=4,
                           terminal_on_life_loss=False, clip_reward=training)
        return Monitor(env, filename=str(OUT / "logs" / "training") if training else None,
                       override_existing=not append)
    env = DummyVecEnv([factory])
    env = VecFrameStack(env, n_stack=4, channels_order="last")
    return VecTransposeImage(env)

def evaluate(model=None, episodes=30, random_policy=False, offset=10000):
    env = make_env(training=False)
    rows = []
    try:
        for i in range(episodes):
            seed = SEED + offset + i
            env.seed(seed); env.action_space.seed(seed)
            obs = env.reset(); total = 0.0; length = 0
            while True:
                action = np.array([env.action_space.sample()]) if random_policy else model.predict(obs, deterministic=True)[0]
                obs, reward, done, _ = env.step(action)
                total += float(reward[0]); length += 1
                if done[0]: break
            rows.append(dict(seed=seed, reward=total, length=length))
    finally:
        env.close()
    return pd.DataFrame(rows)

probe = make_env()
assert probe.observation_space.shape == (4, 84, 84)
print("Observation:", probe.observation_space, "Actions:", probe.action_space)
probe.close()
'''

HELPERS = '''from stable_baselines3.common.callbacks import BaseCallback

MODEL_LATEST = OUT / "models" / "latest"
MODEL_BEST = OUT / "models" / "best"
EVAL_CSV = OUT / "results" / "evaluation_history.csv"
REPLAY = OUT / "models" / "replay_buffer.pkl"

class PeriodicEvaluation(BaseCallback):
    def __init__(self, every_steps, eval_episodes=20, save_replay=False,
                 minimum_timesteps=0, minimum_episodes=0, stop_at_episodes=None,
                 episode_counter=None):
        super().__init__()
        self.every_steps = every_steps
        self.eval_episodes = eval_episodes
        self.save_replay = save_replay
        self.minimum_timesteps = minimum_timesteps
        self.minimum_episodes = minimum_episodes
        self.stop_at_episodes = stop_at_episodes
        self.episode_counter = episode_counter
        self.best_mean = -np.inf
        if EVAL_CSV.exists():
            old = pd.read_csv(EVAL_CSV)
            eligible = old[(old.timesteps >= minimum_timesteps) &
                           (old.training_episodes >= minimum_episodes)]
            if len(eligible): self.best_mean = float(eligible.mean_reward.max())
    def _on_training_start(self):
        self.next_eval = (self.model.num_timesteps // self.every_steps + 1) * self.every_steps
        log_path = OUT / "logs" / "training.monitor.csv"
        self.completed_episodes = len(pd.read_csv(log_path, comment="#")) if log_path.exists() else 0
        if self.episode_counter is not None:
            self.episode_counter["episodes"] = self.completed_episodes
    def _on_step(self):
        self.completed_episodes += int(np.asarray(self.locals["dones"]).sum())
        if self.episode_counter is not None:
            self.episode_counter["episodes"] = self.completed_episodes
        if self.model.num_timesteps < self.next_eval:
            return self.stop_at_episodes is None or self.completed_episodes < self.stop_at_episodes
        scores = evaluate(self.model, episodes=self.eval_episodes)
        mean = float(scores.reward.mean())
        finished = self.completed_episodes
        row = pd.DataFrame([dict(timesteps=self.model.num_timesteps,
                                 mean_reward=mean, std_reward=float(scores.reward.std(ddof=1)),
                                 episodes=self.eval_episodes, training_episodes=finished)])
        old = pd.read_csv(EVAL_CSV) if EVAL_CSV.exists() else pd.DataFrame()
        pd.concat([old, row], ignore_index=True).to_csv(EVAL_CSV, index=False)
        self.model.save(MODEL_LATEST)
        if self.save_replay: self.model.save_replay_buffer(REPLAY)
        if (self.model.num_timesteps >= self.minimum_timesteps and
                finished >= self.minimum_episodes and mean > self.best_mean):
            self.best_mean = mean
            self.model.save(MODEL_BEST)
        print("Evaluation", row.to_dict("records")[0], "best", self.best_mean, flush=True)
        self.next_eval += self.every_steps
        return self.stop_at_episodes is None or finished < self.stop_at_episodes

def load_or_create(cls, env, kwargs, replay=False):
    if MODEL_LATEST.with_suffix(".zip").exists():
        model = cls.load(MODEL_LATEST, env=env, device=DEVICE)
        if replay:
            if not REPLAY.exists(): raise FileNotFoundError(f"Missing replay buffer: {REPLAY}")
            model.load_replay_buffer(REPLAY)
        print("Resumed at", model.num_timesteps, "timesteps")
        return model
    return cls(env=env, device=DEVICE, seed=SEED, verbose=1, **kwargs)
'''

def save(name, title, cells):
    nb = nbf.v4.new_notebook(cells=[m(title)] + cells)
    nb.metadata["kernelspec"] = dict(display_name="Python 3", language="python", name="python3")
    nb.metadata["language_info"] = dict(name="python")
    nbf.validate(nb)
    nbf.write(nb, ROOT / name)
    print(ROOT / name)

def standard_tail(algorithm, env_name):
    cart = env_name == "CartPole"
    return [
        m("## Independent evaluation, learning curves and final outputs\n\nThe random baseline and trained policy use identical evaluation seeds. The result table is the source for the report; higher mean return is better."),
        c(f'''best_file = MODEL_BEST.with_suffix(".zip")
if not best_file.exists(): raise FileNotFoundError("No best model saved; complete training first.")
best = {algorithm}.load(best_file, device=DEVICE)
random_results = evaluate(random_policy=True, episodes=30)
trained_results = evaluate(best, episodes=30)
random_results.to_csv(OUT / "results" / "random_episodes.csv", index=False)
trained_results.to_csv(OUT / "results" / "trained_episodes.csv", index=False)
summary = pd.DataFrame([dict(policy="random", episodes=30, mean=random_results.reward.mean(), std=random_results.reward.std(ddof=1)),
                        dict(policy="{algorithm}", episodes=30, mean=trained_results.reward.mean(), std=trained_results.reward.std(ddof=1))])
summary.to_csv(OUT / "results" / "summary.csv", index=False)
display(summary.round(2))
print("Best-model training timesteps:", best.num_timesteps)
print("Outperforms random:", bool(trained_results.reward.mean() > random_results.reward.mean()))
'''),
        c('''training = pd.read_csv(OUT / "logs" / "training.monitor.csv", comment="#")
training["rolling100"] = training.r.rolling(100, min_periods=20).mean()
fig, ax = plt.subplots(figsize=(9,4))
ax.plot(training.r.to_numpy(), alpha=.15, label="training episode return")
ax.plot(training.rolling100.to_numpy(), label="rolling mean (100)")
ax.set(xlabel="Episode", ylabel="Training return", title="Training progress")
ax.legend(); ax.grid(alpha=.2); fig.tight_layout()
fig.savefig(OUT / "figures" / "training.png", dpi=160); plt.show()

evaluations = pd.read_csv(EVAL_CSV)
fig, ax = plt.subplots(figsize=(9,4))
ax.plot(evaluations.timesteps, evaluations.mean_reward, marker="o")
ax.axhline(random_results.reward.mean(), color="gray", linestyle="--", label="random baseline")
ax.set(xlabel="Training timesteps", ylabel="Raw evaluation return", title="Independent evaluation")
ax.legend(); ax.grid(alpha=.2); fig.tight_layout()
fig.savefig(OUT / "figures" / "evaluation.png", dpi=160); plt.show()
'''),
        m("## Record the best policy\n\nThis cell records one complete episode. The video score is separate from the 30 episode evaluation mean."),
        c(('''from gymnasium.wrappers import RecordVideo
env = RecordVideo(gym.make("CartPole-v1", render_mode="rgb_array"),
                  video_folder=str(OUT / "videos"), name_prefix="best",
                  episode_trigger=lambda episode: episode == 0, disable_logger=True)
obs, _ = env.reset(seed=SEED + 40000)
video_return = 0.0
while True:
    action, _ = best.predict(obs, deterministic=True)
    obs, reward, terminated, truncated, _ = env.step(int(action))
    video_return += float(reward)
    if terminated or truncated: break
env.close()
video_path = next((OUT / "videos").glob("best-episode-0.mp4"))
print("Video return:", video_return, "file:", video_path)
display(Video(str(video_path), embed=True))
''' if cart else '''import imageio.v2 as imageio
env = make_env(training=False, record=True)
env.seed(SEED + 40000)
obs = env.reset(); video_return = 0.0
video_path = OUT / "videos" / "best.mp4"
try:
    with imageio.get_writer(video_path, fps=30, codec="libx264") as writer:
        while True:
            writer.append_data(np.asarray(env.render()))
            action, _ = best.predict(obs, deterministic=True)
            obs, reward, done, _ = env.step(action)
            video_return += float(reward[0])
            if done[0]: break
finally:
    env.close()
print("Video return:", video_return, "file:", video_path)
display(Video(str(video_path), embed=True))
''')),
        m("## Submission check\n\nBefore submission: run all cells, keep notebook outputs, verify the model and MP4, and copy exact numbers from `summary.csv` into the report. Include the AI usage declaration."),
        c(f'''assert best_file.exists() and video_path.exists()
assert len(trained_results) == 30
assert best.num_timesteps >= {1000000 if not cart else 0}
{'assert finished >= TARGET_EPISODES' if cart else 'assert model.num_timesteps == TARGET_TIMESTEPS'}
print("Artifacts verified in", OUT)
'''),
    ]

def classic(algorithm):
    is_dqn = algorithm == "DQN"
    name = f"CartPole_{algorithm}_Colab.ipynb"
    title = f"# CartPole — {algorithm} (Colab)\n\nConfigured training budget: 1,000 completed training episodes (not 1,000 steps). Custom ANN. " + ("This notebook runs on Colab CPU or GPU automatically. " if is_dqn else "") + "Set `USE_DRIVE=True` to retain checkpoints after a Colab disconnect. This file has no fabricated results."
    install = c('%pip -q install "gymnasium[classic-control]" "stable-baselines3[extra]" moviepy imageio-ffmpeg pandas matplotlib')
    setup_source = SETUP
    if is_dqn:
        setup_source = setup_source.replace(
            'if not th.cuda.is_available():\n    raise RuntimeError("In Colab choose Runtime > Change runtime type > T4 GPU, then reconnect.")\nDEVICE = "cuda:0"\nprint("GPU:", th.cuda.get_device_name(0), "PyTorch:", th.__version__)',
            'DEVICE = "cuda:0" if th.cuda.is_available() else "cpu"\nprint("Device:", DEVICE, "PyTorch:", th.__version__)\nif DEVICE == "cpu":\n    print("CUDA unavailable; CartPole DQN will train on CPU.")\nelse:\n    print("GPU:", th.cuda.get_device_name(0))',
        )
    experiment = "cartpole_dqn_episode_schedule_v2" if is_dqn else f"cartpole_{algorithm.lower()}"
    setup = c(f'EXPERIMENT = "{experiment}"\n' + setup_source + '\nfrom stable_baselines3 import ' + algorithm)
    training = f'''# Stop after 1,000 completed training episodes; the step cap only guards against a stalled run.
TARGET_EPISODES = 1_000
MAX_TOTAL_STEPS = 500_000
env = make_train_env(append=MODEL_LATEST.with_suffix(".zip").exists())
model = load_or_create({algorithm}, env, MODEL_KWARGS, replay={is_dqn})
started = time.time()
log_path = OUT / "logs" / "training.monitor.csv"
completed = len(pd.read_csv(log_path, comment="#")) if log_path.exists() else 0
remaining = max(0, MAX_TOTAL_STEPS-model.num_timesteps)
if completed < TARGET_EPISODES and remaining:
    {'episode_counter = {"episodes": completed}' if is_dqn else 'episode_counter = None'}
    {'model.exploration_schedule = lambda _progress: max(0.05, 1.0 - 0.95 * min(episode_counter["episodes"] / 800, 1.0))' if is_dqn else 'pass'}
    {'model.exploration_rate = model.exploration_schedule(0)' if is_dqn else 'pass'}
    callback = PeriodicEvaluation(every_steps=5000, eval_episodes=20,
                                  save_replay={is_dqn}, minimum_episodes=TARGET_EPISODES,
                                  stop_at_episodes=TARGET_EPISODES,
                                  episode_counter=episode_counter)
    model.learn(total_timesteps=remaining,
                reset_num_timesteps=False,
                callback=callback)
    model.save(MODEL_LATEST)
    {'model.save_replay_buffer(REPLAY)' if is_dqn else 'pass'}
env.close()
finished = len(pd.read_csv(OUT / "logs" / "training.monitor.csv", comment="#"))
print("Completed episodes:", finished, "timesteps:", model.num_timesteps,
      "elapsed seconds:", round(time.time()-started,1))
assert finished >= TARGET_EPISODES, "Episode target not reached; inspect training and extend MAX_TOTAL_STEPS."
{'assert model.exploration_rate <= 0.051' if is_dqn else 'pass'}
if not MODEL_BEST.with_suffix(".zip").exists():
    scores = evaluate(model, episodes=20)
    model.save(MODEL_BEST)
    row = pd.DataFrame([dict(timesteps=model.num_timesteps,
                             mean_reward=float(scores.reward.mean()),
                             std_reward=float(scores.reward.std(ddof=1)),
                             episodes=20, training_episodes=finished)])
    old = pd.read_csv(EVAL_CSV) if EVAL_CSV.exists() else pd.DataFrame()
    pd.concat([old,row],ignore_index=True).to_csv(EVAL_CSV,index=False)
'''
    kwargs = ('''MODEL_KWARGS = dict(policy="MlpPolicy", policy_kwargs=POLICY_KWARGS,
    learning_rate=3e-4, buffer_size=100000, learning_starts=1000,
    batch_size=64, gamma=.99, train_freq=4, gradient_steps=1,
    target_update_interval=2000, exploration_initial_eps=1.0,
    exploration_fraction=.1, exploration_final_eps=.05)
''' if is_dqn else '''MODEL_KWARGS = dict(policy="MlpPolicy", policy_kwargs=POLICY_KWARGS,
    learning_rate=3e-4, n_steps=1024, batch_size=64, n_epochs=10,
    gamma=.99, gae_lambda=.95, clip_range=.2)
''')
    cells=[m("## Setup"),install,setup,m("## Environment, evaluation and custom ANN"),c(CART_ENV),c(ANN),
           m("## Training and checkpoints\n\nThe stopping target is 1,000 completed episodes. Evaluation runs every 5,000 steps; only checkpoints after the episode target are eligible for final selection. Training returns include exploratory actions, while evaluation uses a deterministic policy, so the two curves measure different things. " + ("DQN uses a 3e-4 learning rate. Its epsilon now decays from 1.0 to 0.05 across the first 800 completed episodes, independent of the 500,000-step safety cap. This v2 run uses a new output folder so the old checkpoint is not silently reused." if is_dqn else "PPO uses a 3e-4 learning rate, 1,024-step rollouts and 64-sample minibatches. Its stochastic policy supplies exploration; it has no epsilon-greedy parameter.")),c(HELPERS+kwargs),c(training)]
    cells+=standard_tail(algorithm,"CartPole")
    save(name,title,cells)

def breakout(algorithm):
    is_dqn=algorithm=="DQN"
    name=f"Breakout_{algorithm}_Colab.ipynb"
    title=f"# Breakout — {algorithm} (Colab GPU)\n\nConfigured training budget: 10,000,000 environment steps. Custom CNN, random baseline, independent raw reward evaluation, checkpoint and MP4. Use Google Drive for durable checkpoints. This file has no fabricated results."
    install=c('%pip -q install "gymnasium[atari,accept-rom-license]" "stable-baselines3[extra]" ale-py autorom moviepy imageio-ffmpeg pandas matplotlib')
    setup=c(f'EXPERIMENT = "breakout_{algorithm.lower()}"\n'+SETUP+'\nfrom stable_baselines3 import '+algorithm)
    kwargs=('''def learning_rate_schedule(progress_remaining):
    return 2.5e-5 + (1e-4 - 2.5e-5) * progress_remaining

MODEL_KWARGS = dict(policy="CnnPolicy", policy_kwargs=POLICY_KWARGS,
    learning_rate=learning_rate_schedule, buffer_size=50000, learning_starts=50000,
    batch_size=32, gamma=.99, train_freq=4, gradient_steps=1,
    target_update_interval=10000, exploration_fraction=.1,
    exploration_final_eps=.01, optimize_memory_usage=True,
    replay_buffer_kwargs=dict(handle_timeout_termination=False))
''' if is_dqn else '''def learning_rate_schedule(progress_remaining):
    return 2.5e-5 + (2.5e-4 - 2.5e-5) * progress_remaining

MODEL_KWARGS = dict(policy="CnnPolicy", policy_kwargs=POLICY_KWARGS,
    learning_rate=learning_rate_schedule, n_steps=2000, batch_size=250, n_epochs=4,
    gamma=.99, gae_lambda=.95, clip_range=.1, ent_coef=.01)
''')
    training=f'''TARGET_TIMESTEPS = 10_000_000
env = make_env(training=True, append=MODEL_LATEST.with_suffix(".zip").exists())
model = load_or_create({algorithm}, env, MODEL_KWARGS, replay={is_dqn})
started = time.time()
remaining = max(0, TARGET_TIMESTEPS-model.num_timesteps)
if remaining:
    model.learn(total_timesteps=remaining, reset_num_timesteps=False,
                callback=PeriodicEvaluation(every_steps=100000, eval_episodes=10,
                                            save_replay={is_dqn}, minimum_timesteps=1_000_000))
    model.save(MODEL_LATEST)
    {'model.save_replay_buffer(REPLAY)' if is_dqn else 'pass'}
    print("Cumulative timesteps:", model.num_timesteps, flush=True)
env.close()
print("Training timesteps:", model.num_timesteps, "elapsed seconds:", round(time.time()-started,1))
assert model.num_timesteps == TARGET_TIMESTEPS
'''
    cells=[m("## Setup"),install,setup,m("## Atari environment and custom CNN\n\nThe environment uses four stacked 84×84 grayscale frames. Training reward is clipped; evaluation reports raw game reward."),
           c(ATARI_ENV),c(CNN),m("## Training and checkpoints\n\nRun 10 million timesteps per algorithm. Learning rate decays across the full run. " + ("DQN first fills 50,000 replay transitions, then epsilon falls from 1.0 to 0.01 during the first 10% (1 million steps); evaluation checkpoints from 1 million onward can be selected." if is_dqn else "PPO uses policy entropy (not epsilon-greedy) for exploration, 2,000-step rollouts and 250-sample minibatches; evaluation checkpoints from 1 million onward can be selected.") + " Colab may disconnect; choose Google Drive persistence before training. DQN also saves replay memory."),
           c(HELPERS+kwargs),c(training)]
    cells+=standard_tail(algorithm,"Breakout")
    save(name,title,cells)

classic("DQN"); classic("PPO"); breakout("DQN"); breakout("PPO")

# Pendulum: retain the original Q-learning implementation and separate it from the
# other four methods. Replace local paths/setup, and leave outputs empty for Colab.
source=nbf.read(ROOT.parent / "Pendulum_Q_Learning.ipynb",as_version=4)
source.cells[0].source = "# Pendulum — discretised Q-Learning (Colab)\n\nMandatory TD experiment. At least 1,000 training episodes. Run and save all outputs before submission."
source.cells[4].source = '%pip -q install "gymnasium[classic-control]" numpy pandas matplotlib moviepy imageio-ffmpeg'
source.cells[5].source = source.cells[5].source.replace(
    'ROOT_DIR = Path.cwd()',
    '''USE_DRIVE = False
if USE_DRIVE:
    from google.colab import drive
    drive.mount("/content/drive")
    ROOT_DIR = Path("/content/drive/MyDrive/43008_assignment2")
else:
    ROOT_DIR = Path("/content/43008_assignment2")''')
source.cells[9].source = source.cells[9].source.replace('"training_episodes": 50000','"training_episodes": 3000')
source.cells[25].source = source.cells[25].source.replace('**3,000 episodes**','**the executed episode count shown above**')
for cell in source.cells:
    if cell.cell_type=="code":
        cell.execution_count=None; cell.outputs=[]
source.metadata["kernelspec"] = dict(display_name="Python 3",language="python",name="python3")
nbf.validate(source)
nbf.write(source,ROOT/"Pendulum_Q_Learning_Colab.ipynb")
print(ROOT/"Pendulum_Q_Learning_Colab.ipynb")
