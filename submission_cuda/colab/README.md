# Assignment 2 Colab notebooks

Each file contains one environment and one method:

| Notebook | Configured training amount |
| --- | --- |
| `CartPole_DQN_Colab.ipynb` | 1,000 completed episodes |
| `CartPole_PPO_Colab.ipynb` | 1,000 completed episodes |
| `Breakout_DQN_Colab.ipynb` | 10,000,000 environment steps |
| `Breakout_PPO_Colab.ipynb` | 10,000,000 environment steps |
| `Pendulum_Q_Learning_Colab.ipynb` | 3,000 completed episodes |

Open each notebook separately in Google Colab. For the DQN/PPO notebooks select a GPU runtime. In the setup cell, change `USE_DRIVE = True` before long training so checkpoints survive a Colab disconnection. Run cells in order, review the independent evaluation against the random baseline, and keep all cell outputs when saving the final notebook.

The four DQN/PPO notebooks save periodic `latest` checkpoints and a best evaluated model. DQN also saves replay memory. CartPole stops after 1,000 completed episodes (with a 500,000-step safety cap); Breakout stops at 10 million cumulative environment steps. CartPole DQN now decays epsilon from 1.0 to 0.05 over the first 800 completed episodes, independent of the safety cap; this corrected run writes to `cartpole_dqn_episode_schedule_v2` to preserve the earlier experiment. Breakout DQN decays epsilon over the first 1 million steps; both Breakout methods reduce learning rate across the 10-million-step run. PPO explores through its stochastic policy, not epsilon-greedy exploration. Training returns include exploratory actions and are not directly comparable with deterministic evaluation returns. Do not compare clipped Atari training rewards directly with raw evaluation rewards.

The Pendulum notebook retains the original tabular Q-Learning approach, with paths and package setup adapted to Colab. It starts a fresh run when executed. To continue an existing local Pendulum run, migrate that run's table and history separately rather than claiming the old episodes were trained in Colab.

These notebooks have not been run with full assignment training. They intentionally contain no output. Before Canvas submission, execute and save them, verify the generated CSV, plots, model files and MP4, complete the report and AI use declaration, and make every reported number match the notebook output.
